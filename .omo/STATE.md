# 本轮状态

## 2026-11-24（v2安装后初始化向导，当前）

**当前状态：V2_READY_USB_VERIFIED_EJECT_BLOCKED（2026-11-24）。** 安装后初始化向导v2已实现并写入FLEET-SETUP的新目录`FLEET-SETUP-20261124`，45个清单文件/390,083字节逐一读回通过；旧`FLEET-SETUP-20261123`的33文件前后SHA一致，官方Ubuntu/PVE安装盘未改。正常弹出两次exit1，11:01:59 CST详细回执显示loginwindow阻止卸载；未force、未结束系统/用户进程，资料盘仍挂载。关闭相关窗口后从Finder正常弹出，未成功前不要直接拔盘。

当前执行从[向导说明](../ops/fleet-setup/README.md)和[装机任务书](../docs/superpowers/plans/2026-11-23-fleet-install-agent-tasks.md)接续：Ubuntu `sudo bash setup.sh`、PVE root `bash setup.sh`，guided apply/plan/check已实现；联网/Python3.9+等前提按说明核实，缺Python需人工最小引导。此工具仅安装后初始化，不选盘装系统；只读角色与旧NAT、PVE工作负载保护保留。

main定向67项合同通过（94.891秒），61+6项独立双解释器复核CLEAR；真实Ubuntu24基线、SSH首次socket激活及幂等已覆盖，Ubuntu26最终包实际首装/check/repeat均PASS，专用QA容器和VM已停止。以上不是全仓全绿或六台现场验收；PVE实机、Tailscale真实登录、x86启动及六台安装仍未做。 较晚交付证据取[介质交接](../docs/superpowers/plans/2026-11-23-usb-media-and-preload-handoff.md)，v1人工配方和旧弹出状态留历史，不能当成本次已弹出。

## 2026-11-24（v1安装U盘与预置材料，早期历史）

**较晚实际状态**：替代PVE32GB的v3于2026-11-24 07:26:24—07:29:02 CST完成，complete=true / VERIFIED_EJECTED / DA_GUARD_RELEASED_AFTER_EJECT；两写及两读各累计3,412,357,120字节，两遍回读SHA均匹配官方ISO。目标DA拒挂实测通过、写前denied=1，已弹出且随后释放guard、worker退出。Ubuntu64GB已校验并弹出，原PVE64GB不稳停用；v1/v2失败保留，原FAT/旧预置已被覆盖。MBP66文件备份及资料盘33文件回读沿用；资料盘于07:31:04 CST已由ESD-USB改名FLEET-SETUP，改名前后源包/USB原33文件SHA通过、原根目录名称保留；未对旧资料建立全内容SHA基线。最终USB包33个清单文件/301,786字节逐一回读通过，USB实际bundle-only退出0、ok=true/checked=33/errors=[]，FINAL_USB_READBACK_PASS；包已冻结、复制前docs快照不再改，较晚MBP回执及根仓交接页优先。资料盘已于07:35:59 CST实证安全弹出（非force），三支交付介质均已安全弹出。实际x86启动与六台安装均NOT_RUN。证据见[介质交接](../docs/superpowers/plans/2026-11-23-usb-media-and-preload-handoff.md)。

最终当前执行指令以仓库最新prompt、taskbook及本介质交接页为准；USB内docs仅为生成时点快照，沿用已验成品，不为同步文档再次写盘。
以下一段为早期盘点/等待认证时点的历史，不代表当前原FAT仍在或替代PVE仍在等待认证：

用户明确授权检查四支USB并直接制作所需介质。已识别两空64GB作为Ubuntu/PVE启动盘目标、一空32GB已更名FLEETSETUP并写入预置包；另一支32GB有工作资料，2TB外置SSD另行排除。27文件初次USB回读SHA全通过，UbuntuGPG签名和官方完整指纹已通过。启动盘实际写入需本机管理员认证，较晚状态和回执见[介质与预置交接](../docs/superpowers/plans/2026-11-23-usb-media-and-preload-handoff.md)。本授权不扩展主机内置盘；未安装六台目标系统。

## 2026-11-23（装机交接纳入统一总方案v3）

用户随后明确先装机并交其他Agent实施。执行入口为[INSTALL-00—06任务书](../docs/superpowers/plans/2026-11-23-fleet-install-agent-tasks.md)和[启动指令](../docs/superpowers/plans/2026-11-23-fleet-install-agent-prompt.md)，展开适合预置的Ubuntu/PVE/guest基线。任务拆解与文档准备不等于设备已安装，逐盘保留和现网变更范围继续按具体目标处理。

用户指定的五台235H/285H装机handoff已与站点自治设计整合，整体入口仍为[统一总方案v3](../docs/2026-11-23-FLEET-SITE-AUTONOMY-MASTER-PLAN.md)，六台顺序取[预配置手册](../docs/2026-11-23-FLEET-PRECONFIGURATION-RUNBOOK.md)。i9优先验真实任务，285h-02首批只盘点保留；01/03独立PVE，UM870保护原系统；第二235H按路由分支先裁角色。五台子计划提供具体安装细节，不能覆盖全局网络、保盘和原生准入。

本轮保全整合前文档，只读重算MBP现存Ubuntu/PVE ISO的SHA-256并与官方HTTPS摘要匹配；Ubuntu GPG签名、USB写入/启动和系统安装均未通过本轮验证。未改生产设备、网络、原Fleet角色或Task/Run/Claim，未commit/push。旧8项工程失败继续保留；新方案的阶段/结果二维回执不代替正式任务状态。

## 2026-11-23（站点自治总方案与六台预配置设计）

用户要求基于“站内自治、出口可替换、本地自动DNS、Tailscale受控跨站管理”形成全面方案，当前目标架构见[站点自治总方案](../docs/2026-11-23-FLEET-SITE-AUTONOMY-MASTER-PLAN.md)，现场步骤见[六台预配置手册](../docs/2026-11-23-FLEET-PRECONFIGURATION-RUNBOOK.md)。保留3×285H、2×235H、UM870在家临时配置后回单位的范围，所有既有数据默认保留。

已形成路由分支、职责/系统矩阵、DHCP/DNS与命名、访问策略、D0—D4、迁移/回退及恢复验收设计；路由硬件/接入权限和盘级范围仍未据计划自动决定。原infra-ops-01优先保留Ubuntu，第二235H仅在明确选择、NIC核验和具体系统处置获准后考虑专用OPNsense。NAS旧规格冲突与上轮工程8失败继续保留。本轮文档不创建正式Task/Run/Claim，不改设备、网络、活动数据库或原ADR；未commit/push。

## 2026-11-23（仓库收口与两地舰队接续）

当前入口为[舰队现况与任务接续](../docs/2026-11-23-FLEET-CURRENT-STATE.md)和[网络与安装计划](../docs/2026-11-23-FLEET-NETWORK-AND-INSTALL-PLAN.md)。用户已确认MBP回家，6台待上线主机=3台285H+2台235H+1台UM870；这是休假几天在家预配置的单位舰队，完成后用于单位，不是家庭常驻节点。单位现留双Studio、M4 Pro、i9、x99、10台bot（含2台未初始化）及NAS。逐台身份仍待核，不当作旧bot池，也不与历史mini-ts身份冲突机器强行绑定。

本轮授权先整理状态与规划。原工作树/index已仓外保全，3个冲突现已合并，本轮新增暂存仅限原3个冲突文件，保留既有其他改动。锚点/端口历史配置实际有调整，原日期/UUID未现场重采证；AGENTS现役nodes口径6→7订正，与原清单7nodes+8bot对齐。4模块220项合同通过、project_check退出0；Python3.15.2完整unittest退出1，4418项/248.075秒，8失败、7跳过，全仓未通过。失败涉及AGENTS计数/体积、5个候选测试CI接线、门禁静态基线漂移及Ops Engine标准库白名单。Python3.13.18仅复验原8个失败case，8/8同样失败、errors0/skips0，排除3.15特有因素；原151文件备份及HEAD1e8e5e5逐字比对确认8项失败条件本轮前已有，但原树有语法冲突，不声称此前已实际跑出8fail。compute_capability_probe三面仅probe_sha256滞后，红码[4]/[5]/[2]、nonred[0,3]未变，人工面0漂、38match/3drift；signal/selectors实证为标准库，固定白名单漏列，本轮未修这些代码/基线。运行验收仍未完成。未commit/push，未改生产设备、网络或原生任务。物理位置更新不更改数据授权域，UM870既有系统/VM/磁盘数据继续保护。

Fleet原清单记载一台235H于11月10日已装Ubuntu、登记active，并有单位固定地址/双网口DHCP、IPforward/NAT和10秒egress-guard；两台235H哪台对应此记录仍待核，另一台不推定已安装。UM870已有PVE/VM自启与vzdump，另有同盘目录假冗余历史。这些是原记录，不是本轮远端实测；在家未上线不等于空机。先核既有系统、数据及转发/守护，不直接复用旧单位出口配置到家网；285H预登记名不作实物事实。用户未回答磁盘保留问题，六台全部保留现有磁盘与数据，不授权擦盘；临时预配置地点不扩展单位数据授权域。

原61项候选、29项HOP3与58项V6.1分别保留来源和责任，不能相加为待办或据候选状态计算完成率。11月18日 crosswalk 为历史快照（28 BLOCKED/24 PARTIAL/3 CONFLICT/3 UNKNOWN，58项 UNBOUND），不等于今天在线状态或工程准入。既有成果继续保留，runtime、独立恢复、控制面和真实业务价值缺口仍未闭合。以下各节均为其标注日期的历史记录。

## 2026-11-08（系统深度体检波：**入口层与状态层对齐**）

- **体检范围**：mini ＋ MBP 两台机；三仓 = 本仓 `work-agent` ＋ `fleet-ops` ＋ `dotfiles`（omostation `~/Workspace` 作为只读引用面）。⚠ **本波只改文档层与状态层对齐，不改脚本/代码**（唯一例外：`scripts/sched_health_check.py` 增一项 crontab 重复条目检测）。
- **本轮修掉的入口层陈旧点**：
  ① `README.md` 网络地图 —— bot-04/05「待装」与「计划网关（等 360 P1 WISP）」是 17 天前的旧图，已按 `tasks/USER-ACTIONS.md` #2 / #14 的 ✅ 记录订正，并改成指向权威清单的指针。
  ② `docs/NEXT-PLAN.md` —— 基线 `d74ef18` 已过期（落后 474 个提交），状态表里 `#3` / `#14` 的 ⏸ 与 USER-ACTIONS 的 ✅ 相反，已全部改为指针。
  ③ 三处指向不存在路径的仓内链接（`SLICE-ADMISSION` / `PROJECT-SUMMARY` / `06-SECURITY-APPROVAL`）已改成真实路径；本文件此前停在 2026-10-27（`#60` 波），期间 main 已合入 #212–#220。
  ④ 三份 C2 计划（母计划 / launch / 方案C）此前都没有收口判定、留着 20 条未勾选项 ⇒ 已各加一行判定：母计划与 launch【并入当前主线】，方案C【待用户裁决】（新版本未安装，缺 installer/readback 新版实现与一次非活跃安装＋独立读回回执）。
- **权威现状指针**：机器与服务端现状看 `docs/2026-11-06-RESPIRE-FLEET-VERIFICATION.md`（含 2026-11-07 各增量）；施工与已验证证据看 `tasks/PROGRESS.md`。
- ⚠ **四态不许折**：本波只订正「文档比现实旧」，**没有**把任何「实测没做到」写成「坏了」；不可达 ≠ 不存在、读不到 ≠ 坏了。

2026-11-07 最新家庭/单位规划输入及用户补充现况，统一从[家庭单位v3整合](../docs/architecture/infrastructure-landscape/HOME_OFFICE_V3_INTEGRATION.md)与[29项来源任务对照](../docs/architecture/infrastructure-landscape/HOME_OFFICE_V3_TASK_CROSSWALK.md)继续；原61项候选、FIB证据与正式Broker状态分别保留。

基建多中心分类与实施进度从 [全景入口](../docs/architecture/infrastructure-landscape/README.md#实施阶段入口) 查看；阶段状态在对应实施文档维护，本文件不复制阶段台账或现网读数。

本地可做增量：备份工具与算力动作边界修复已回填，246 项定向测试通过；三份历史包只读摘要校验通过，现场恢复与部署未验收。详情仍在上述整合文档和 `tasks/PROGRESS.md`，不替代正式 Broker 状态。

## 2026-10-27（#60 波：**入口层停更的根因** —— 复位序列弱于对齐契约）

- **题眼**：⚠ W0-5 记的是「发布检出 `projects/omlxc` dirty ⇒ `zhixing-projection-fullrefresh` 一直 exit 1
  ⇒ mini 入口层数据不更新」⇒ ⇒ **本波把根因查到底**。
- **实测那盏红灯**：**266 轮**连续 `failed`，reason 全是 `checkout_or_child_dirty`
  ⇒ **2026-10-23T23:14:55Z → 2026-10-26T18:09:05Z ⇒ 红了 2.8 天**。
- **根因**：⚠ **`checkout_alignment()` 的契约（逐字干净）比复位序列（`submodule update` 不带 `--force`）严**
  ⇒ ⇒ **复位能力弱于对齐契约 ⇒ 永远自愈不了 ⇒ 红灯是必然的，不是意外**。
- **那处「脏」**：⚠ **`omlx_app.py` 一行**（`DEFAULT_MAXIMUM_VERSION` `(0,7,0)`→`(0,8,0)`）
  ⇒ ⇒ ⚠ **是【我们自己】的、已被上游退休的补偿**（上游 `365648f` / PR 99 早已是 `(0,8,0)`）
  ⇒ ⇒ ⚠ **四条路径查过 ⇒ 不参与任何运行时**（守护进程跑已装包且上界已是 `(0,8,0)` · 投影构建只 import
  `embedding_mps` · 无 `PYTHONPATH` · 路由表由守护进程算）⇒ ⇒ **纯死重**。
- ⚠⚠⚥ **真正的假绿在别处**：⚠ **`zhixing-projection-republisher` 每 5 分钟把同一份数据重新包一层**
  （`data_observed_at_preserved: true`）⇒ ⇒ **revision sha 每轮都变、内容却冻结在 10-23**
  ⇒ ⇒ **⇒ 「搬运侧绿灯」≠「链路活」** ⇒ ⇒ **数据冻结窗口 == 红灯窗口（2.8 == 2.8）**。
- **改法**：① 恢复那一行（发布检出与钉住提交逐字一致）② **omostation PR #4908**：`submodule update` **加 `--force`**
  ⇒ 合同测试 **24 → 27**（**真跑 git** 的一条 ＋ **接线层**一条）⇒ **负对照**：去掉 `--force` ⇒ 恰好 **2 条**变红
  ⇒ ⇒ CI **16 绿** ⇒ 已合 `main`（`8b82357b`）⇒ ⇒ `~/Workspace` 已快进（⚠ **别人的 16 条 dirty 一条没动**）。
- **验收**：⚠ **作业 exit 0**（原 1）· **新 revision `67c1eb5e`：`generated_at`/`observed_at` = 今天 · 来源 sha = 当前 `origin/main` · 台账 557/568**
  ⇒ ⇒ ✅ **入口层年龄 2.84 天 → 0.02 天**（`measured_from 2026-10-26`）⇒ ⇒ ⚠ **防假绿已做**（与修复前那份 `563/554` · 10-23 逐项对比）。
- **刷真值**：§0.1 §4.7 ＋ §7 规划层行 ＋ §9 B1 行 ＋ AGENTS.md 的旧两层根因 ⇒ **全部改成三层（第三层已修）**。
- ⚠ **过期声明一并清**：⚠ **「5 节残留的小节序号重复」已过期**（结构体检：**§5.x 106 个全唯一** · **推广规则 181 个全唯一** · 重复桶全空）。
- ⚠ **剩下的债（仍属「窗口」那一格）**：⚠ **omostation 的 `projects/omlxc` gitlink 仍钉在 `af4a4af`（比上游旧）**
  ⇒ ⇒ ⚠ **`~/Workspace` 那份已在 `dff3abf`（含 `(0,8,0)`）** ⇒ ⇒ ⚠ **要动 gitlink 须先协调 `~/Workspace/projects/omlxc`**。
- ⚠ **下一波的探针题**：⚠ **`planning_probe` 的 `entry` 只量「产物年龄」，不问「产它的那一环还活着吗」**
  ⇒ ⇒ ⚠ **那 2.8 天里探针如实报了 `age_days = 2.84` ⇒ ⇒ 假绿在文档的解释里，不在探针里**
  ⇒ ⇒ ⇒ **⇒ 探针要加一条判据：搬运侧绿灯 ≠ 链路活 ⇒ ⇒ 必须看生产侧那一环**（⚠ **本波没做**）。
- 📌 **本波推广规则**：**第二百七十一版**「一个读数要靠解释才合理 ⇒ 那个解释就是要去查的线索」
  · **第二百七十二版**「校验比修复严 ⇒ 红灯是必然的，不是意外」
  · **第二百七十三版**「搬运侧绿灯 ≠ 链路活」
  · **第二百七十四版**「『不碰他人的 dirty』的前提是『它确实是别人的』⇒ 只凭『有 dirty』就退让 ⇒ 等于把『需要判断』当成『需要放弃』」。

## 2026-10-26（#59 波：**「不可判」必须能过期** —— 让「读不到」进声明层）

- **触发**：#58 的巡检器在 MBP 上**点名了 16 条此刻核不了的声明** ⇒ ⇒ ⚠ **而 §0.1 的两行还在断言旧数**
  ⇒ ⇒ ⚠⚥ **「§0.1 每行都写了 measured_from」救不了它** —— ⚠ **那一行写的是当天 ⇒ 看着是当天的读数
  ⇒ ⇒ 而它当天已经核不出来了**。
- ⚠⚥⚠⚣ **关键设计问题**：**散文里的「不可判」不会自己过期** ⇒ ⇒ ⚠ **机器修好之后那句话就变成谎言**
  ⇒ ⇒ ✅ **⇒ 让「不可判」进声明层**（⚠ **声明是逐路径、逐机器的 ⇒ ⇒ 那是唯一能机器精确表达「这台机读不到」的地方**）
  ⇒ ⇒ ✅ **⇒ 它会自过期**：⚠ **读到数 ⇒ 与「不可判」不符 ⇒ 判红 ⇒ ⇒ 有人去刷回真值**。
- **改了什么**：⚠ **共享实现**（`scripts/_declared_vs_measured.py` · 一份字节 · 13 个探针共用）：
  声明值可为「不可判」· ⚠ **「不可判」+ 读不到 ⇒ 仍 `UNREADABLE`**（⚠ **不许变 MATCH** ⇒ 否则探针说「一致」⇒ 假绿）·
  ⚠ **读到数 ⇒ `MISMATCH`（自过期）** · ⚠ **不许算进 machine_relative**。
  ⚠ **声明**：**16 条 @mbp 声明**改成「不可判」（⚠ **只改 @mbp** ⇒ **mini 那份一个字没动**）。
  ⚠ **散文**：§0.1 三行 ＋ §7 七行 ⇒ 「⚠ MBP 侧不可判（目录不可读）⚠ 上次可核 X」。
- ⚠⚠⚥ **手术自检四道**（⚠ **「按机器刷声明」是带偏移的写操作**）：**声明条数 167 不变** ·
  ⚠ **同 (路径,机器) 冲突 0 处**（⚠ **§0.1 与 §7 必须同时改** ⇒ ⚠ **漏一处就被探针判成「方案自相矛盾」**
  ⇒ ⇒ **那是本仓自己的守卫在帮我**）· ⚠ **声明块无连续反引号** · ⚠ **§0.1 每行读数列 ≤ 420**。
- ⚠⚠⚥ **巡检器承载的那条【跨探针判据】** —— ⚠ **「本机此刻核不了的声明，文档必须承认它」**（逐路径逐机器）
  ⇒ ⇒ ⚠ **它要说「本机此刻核不了哪些」⇒ 要看完所有探针的读数 ⇒ ⇒ 没有跨探针的角色 ⇒ 这条判据没人能承载**
  ⇒ ⇒ ⚠⚥ **⇒ 「补一个聚合角色 ＝ 造读数总线 ＝ §4.9 明令禁止」这条推理，在【这一条】上站不住**
  ⇒ ⇒ ✅ **⇒ 「要不要装巡检器」现在有了一个具体答案**（⚠ **仍要用户点头** ⇒ `#58`）。
- **验收**：合同测试 **+13 项**（共享实现 6 ＋ 巡检器 7）⇒ **65 ＋ 38 项全绿** ·
  变异层 **`s5109` 8/8**（⚠ **十九层 220 点**）⇒ ⇒ ⚠ **其中一条当场是【等价变异】**
  （⚠ **「『不可判』永不过期」那个分支是多余的 ⇒ ⇒ 删掉死代码，换成一个真能抓的**）·
  ⚠⚠⚥ **锚点体检当场抓到【尺子演进带崩的老锚点】**（`shared` 层 `Y06`/`Y07` 锚的是 `d.get('value')`，
  现在代码里是局部变量 `declared`）⇒ ⇒ ⚠ **同一个意思，但锚点必须跟着走** ⇒ ⇒ ✅ **已重新对锚**。
- ⚠⚠⚥⚠⚣ **尺子抓到了本波自己的回归**（⚠ **跑全十八层时，`s5108` 从 16/16 掉到 15/16**
  ⇒ ⇒ ⚠ **`S5108_11`（render 藏起洞）漏网** ⇒ ⇒ ⚠ **而它上一波是抓住的**）：
  ⚠ **根因＝本波给 render 加了「文档没承认/已承认这些洞」两段 ⇒ ⇒ 它们也点了洞的名字**
  ⇒ ⇒ ⚠ **⇒ render 变成【两处点名洞】⇒ ⇒ 而尺子只钉住其中一处 ⇒ ⇒ 杀了一处还剩一处 ⇒ ⇒ 漏网**
  ⇒ ⇒ ✅ **⇒ 洞收成【一段】点名**（路径 ＋ 原因 ＋ 认领 ＋ 责任方）⇒ ⇒ **`s5108` 回到 16/16**
  ⇒ ⇒ ⚠ **并且给「责任方没标出来」单配一个变异点**（⚠ **「桶算错」与「没标出来」是两件事**
  ⇒ ⇒ ✅ **新增 `S5109_08`**）⇒ ⇒ 📌 **推广规则第二百七十版：「一条判据不许散成两处」**
  （⚠ **散开 ⇒ ⇒ 尺子只钉一处 ⇒ ⇒ 漏网是【静默的】**）。
- **两机复验**（PR #185 合入 `main` 之后）：**mini** 58 路径 / 58 一致 / **0 漂移 / 0 洞** /
  13-13 探针 / **exit 0**；**MBP** 55 路径 / 39 一致 / **0 漂移 / 16 洞** / 9-13 探针 / **exit 0**
  ⇒ ⇒ ⚠ **那 16 个洞全部是「文档已承认」（`unacknowledged_count = 0`）**
  ⇒ ⇒ ✅ **⇒ 责任方从「文档」转到「机器」⇒ ⇒ 该修的是 `#60` / `#57`，不是方案**
  ⇒ ⇒ ⚠ **「自过期」还没被实测到**（⚠ **它要等机器修好那天**）。



## 2026-10-26（#58 波：**补「摸网的人」** —— 本机声明巡检器 ＋ 两处【假红】修好）

- **触发**：#57 波刷回 9 条真读数之后，⚠ **没人知道那 9 条腐了多久** ⇒ ⇒ **要补的不是「网」，是【摸网的人】**。
- ⚠⚠⚥ **§5.107 结尾那句「没人核对」被实测推翻了**：§0.1/§7 共 **167 条声明实例 / 113 条去重 / 本机 58 条路径**
  ⇒ ⇒ **58/58 条路径都被某个探针覆盖、58/58 条在本机量得出** ⇒ ⇒ **网是好的** ⇒ ⇒ **真洞两个**：
  ⚠ **① 没人定期去摸**（探针各跑各的一面 ⇒ 不跑就不报 ⇒ 声明悄悄腐）· ⚠ **② 认领了但本机读不到**（⇒ **必须按路径点名**）。
- **已做**：新增 `scripts/declaration_drift_sweep.py`（**元工具，不是探针 ⇒ 探针数仍是 13**）——
  ⚠ **路径粒度六态**（MATCH / MISMATCH / UNREADABLE / UNCLAIMED / PROBE_UNRUN / NOT_REPORTED / CONFLICT）·
  ⚠ **不重算任何判定**（只搬运各探针自己算出的状态 ＋ 归属）· 退出码 **0 / 3 / 4**（**CI 上恒 0 ⇒ 价值在真机**）。
  ⚠ **清单从实物推导**（`scripts/*_probe.py`）⇒ **不可能腐**；`rehearse_card_migration.py` 不叫 `_probe.py` ⇒ 自动排除。
- ⚠⚠⚥ **它第一轮就抓到两处【假红】—— 尺子错了，声明是对的**：
  ① **`channel.statically_dead_entries`** 声明 0 实测 3 ⇒ 根因 **`os.path.expanduser()` 只认开头的 `~`、不认 `$HOME`**
  ⇒ **三个 kems-v3 脚本全都在** ⇒ ✅ 已修 `channel_probe` 的 `expand_home()`（4 个调用点）· 合同测试 **46 → 51**；
  ② **`kems.evidence_count`** 声明 88 实测 89 ⇒ 根因 **`evidence/` 里躺着 `kems-s8-coldstart.py`**（脚本，不是 evidence 产物）
  ⇒ ✅ 已改成**只数 `*.json`** ＋ **单列 `non_artifacts` 桶**（看得见才有人会去清理）· 合同测试 **47 → 49**。
  ⇒ ⇒ 📌 **推广规则第二百六十七版**：**假红差 1 时最容易「就差一个，刷上去吧」—— 而「按机器刷声明」是带偏移的写操作 ⇒ ⇒ 刷上去就成了新基线 ⇒ ⇒ 先查清差的那一个是什么**。
- ⚠⚠⚥ **共享实现的措辞说假话（判定对、措辞错）**：else 分支无脑说「本机没有可比对的声明」，
  而 `bot_dispatch_probe` 实测有 **6 条可比对的声明（5 MATCH ＋ 1 UNREADABLE）** ⇒ ✅ **只改文字、不改判定**
  ⇒ ⇒ 📌 **推广规则第二百六十六版**：**不要按报告的【措辞】判，要按它的【证据】判**。
- **实测（mini，`measured_from 2026-10-26T15:03:55Z`）**：**58 条本机声明路径 · 一致 58 · 漂移 0 · 洞 0** ·
  **13/13 探针跑起来** · **28.1 秒** ⇒ ⇒ ⚠ **§0.1 / §7 一条声明都没改**（⚠ **因为那两处「漂移」查出来都是尺子错了**）。
- ⚠⚠⚥ **复验的坑（§5.85 已有先例）**：**在 worktree 里跑 ⇒ `dispatch.fleet_token_gap` 变 `UNREADABLE`**
  ⇒ 根因 **`.secrets/` 不进 worktree**（gitignore）⇒ ⇒ ⚠ **⇒ 同一个坑会让「洞」凭空多一条** ⇒ **复验必须带 `.secrets/`**。
- **验收**：合同测试 **30 项**（hermetic · 不跑真探针/不读真文档/不扫真仓）· 变异层 **`s5108` 16/16 全被抓住**
  （⚠ **十六层 196 点 ⇒ 十七层 212 点** · **一层跨三个文件**）· `plan_coverage_probe --fail-on-plan-drift` **exit 0**。
- ⚠⚠⚥ **两机复验（合并后，主检出）**：**mini 58 条路径 · 一致 58 · 漂移 0 · 洞 0**（13/13 探针 · 27.2 秒）；
  **MBP 55 条 · 一致 39 · 漂移 0 · 洞 16**（⚠ **9/13 探针** · **12 分 33 秒**）⇒ ⇒ ✅ **两台机漂移都是 0**
  ⇒ ⇒ ⚠ **MBP 那 16 条洞被按路径点名了** ⇒ ⚠ **10 条归 `#57`**（卡片层 5 · 记忆层 5）·
  ⚠ **6 条归新发现的 `#60`**
- ⚠⚠⚥⚠⚣ **⚠ 新发现（#60）：MBP 的 `/Volumes/Model` 的 readdir 也挂住了** —— ⚠ **`ls` 3/3 复现挂住 · `stat` 正常**
  ⇒ ⇒ ⚠ **与 `#57` 的 `~/Documents` 完全同型** ⇒ ⇒ ⚠ **而那个卷撑着 MBP 全部 10 条外置卷模型软链**
  ⇒ ⇒ ⚠⚠ **⇒ 那 6 条「读不到」护着的是「一次整台机本地模型全灭」的事故链**（§5.78 埋的引信）
  ⇒ ⇒ ⚠ **⇒ 若没有这个巡检器，它只以「MBP · Lexar SSD」的手写散文躺在 §7 里 —— 没人知道它此刻读不出来**
  ⇒ ⇒ ⚠ **它比 `#57` 更要紧**（`#57` 断知识层，它断本地推理）⇒ ⇒ 已立 **USER-ACTIONS `#60`**
- **没做的**：⚠ **机器级调度没装**（⚠ **而且「它算不算 §4.9 说的『聚合角色』」要用户判** —— §7「重算成本」那行明写着
  「补一个聚合角色 ＝ 造读数总线 ＝ §4.9 明令禁止」）⇒ 已立 **USER-ACTIONS `#58`**；
  ⚠ **`evidence/` 里那个脚本没动** ⇒ **`#59`**；⚠ **机器级修法（三条）都在 USER-ACTIONS 里**：
  `#57`（`~/Documents`）· **`#60`（`/Volumes/Model`，本波新发现）** · `#59`（挪那个脚本）。

## 2026-10-26（#57 波：方案里的「现在」一次腐了 9 处 ⇒ 全部刷回真读数）

- **触发**：#56 合并后两机复验 ⇒ 顺手跑三个探针的「声明 vs 实测」面 ⇒ ⚠⚠⚥ **三个同时报 `DRIFTED`**。
- **9 条腐声明**（mini 实测）：卡片层 4 条（`adjudication_reachable` 0→**10** · `history_rows` / `imported` / `signed` 0→**392**）·
  记忆层 2 条（`fuel_documents` 0→**1102** · `recall_fueled_entries` 1→**2**）· 台账 3 条（`value_axis_total_count` 412→**417** · 两个轴 403→**407**）。
  ⇒ ⇒ ⚠ **其中只有 2 条是本波自己改的**，其余 7 条是「现实变了、文档没跟上」。
- **已做**：mini / MBP **分别**测、**分别**填 ⇒ 三个探针同时从 `DRIFTED` 转 **`CONSISTENT`**（0 mismatch）·
  §0.1 §4.3 / §4.6 / §4.8 的读数列**与判定列**同步改正（「孤儿 392」「交集 = 0」「燃料本身是坏的」这三句判定句本身也腐了）·
  §7 五行的「现在」列与 `measured_from` 同步（2026-10-25 → 2026-10-26）。
- ⚠⚠⚥ **改声明的方式有个坑（本波踩了）**：按机器刷声明时若**偏移漂移**，会把 `〔机检 …〕` 的**反引号结构写坏** ⇒
  ⇒ 已回滚重做 ⇒ ✅ **加了两道自检**：**声明条数不变（167）＋ 无连续反引号**（§5.107 ② · 推广规则第二百七十版）。
- ⚠⚠⚥ **顺带逮到事故**：**MBP 的 `~/Documents` 整棵树 readdir 挂住**（`InterruptedError [Errno 4]`，3/3 复现）
  ⇒ ⇒ `card_records_probe` 在 MBP 上**崩**、`memory_layer_probe` 在 MBP 上**超时 150 s** ⇒ ⇒ ⚠ **MBP 侧记忆层与卡片层读数现在全部不可判**
  ⇒ ⇒ ⚠ **而 §0.1 的 `@mbp` 那一列还写着旧读数** ⇒ ⇒ ⚠⚠ **那些数现在不是「0」，是「读不到」**（读不到当 0 = 假绿）
  ⇒ ⇒ ⚠ **未代改**（机器级操作，须点头）⇒ 已立 **USER-ACTIONS `#57`**。

## 2026-10-26（#56 三件事全做完 ＋ launchd 判定修好：**两处假绿被拆掉**）

- **触发**：USER-ACTIONS `#56` 的三件事 —— ① 开 bet B1 ② 修台账机读出口 ③ 给 `agent-brief.json` 排「真数据刷新」的调度。
- **① bet 已开**：omostation PR #4904 ⇒ 台账新增 `BET-Y2Q4-T1-05`（Y2Q4 / T1-TRUTH / pending / P0 / L1）＋ canonical Spec
  （omostation `docs/superpowers/specs/2026-10-26-t1-metric-truth-unification.md`，sha256 `054116c1…`）
  ⇒ squash 合入 `main`（`1f635ac64`）⇒ `bet-ledger.py lint` ⇒ **OK -- 568 bets, 16 tracks, no errors**。
  ⇒ ⚠ 它是并发会话的 `BET-Y2Q4-T10-268`（第一次迭代）的**第二次迭代**，两单**不重叠** ⇒ ⇒ **非派生 bet**（蓝图 §10 总数 ≤ 5）。
- **② 机读出口已修**：omostation PR #4905 ＋ #4907 ⇒ `bet-ledger.py list --json` 的 date/datetime 走 `_json_default()` ⇒ `isoformat()`
  ⇒ 实测 568 条：**空格分隔 0 / ISO-T 43 / 纯日期 490 / None 35**
  （⚠ **上游的裸 `default=str` 只做到不崩**，datetime 仍是非 ISO 的空格分隔串）⇒ 合入 `main`（`8e058a808`）。
- **③ 调度已装**：新增 `bin/panorama/materialize-agent-brief.py`（**pointer → manifest → artifact 逐层 sha256 交叉校验 · 原样复制 ·
  附 `provenance` · 源缺失/哈希不符 ⇒ 不写 + 非 0 退出**）⇒ 登记进 script registry（**731**）＋ bin 配额 baseline 同步
  ⇒ launchd 作业 `com.omostation.agent-brief-materialize`（**1800 s**）机器级装上并跑通
  ⇒ `gen-service-configs.py --check` ⇒ **✅ 0 drift (74 launchd services)**。
- ⚠⚠⚥ **拆掉两处假绿**：① **探针的 launchd 分支从来没解析过 `ProgramArguments`** ⇒ **今天任何 launchd 方案的「绿」都是假的**
  ⇒ 修法四处（`parse_launchd_command` / 语义扫描 / 版本要求取自真正写产物的那一跳 / 逐条判定取最好的一条）
  ⇒ 合同测试 **78 → 84** · 新增变异层 `s5104` **5/5 全被抓住**；
  ② **omostation 侧脚本没按仓内约定声明输出路径** ⇒ PR #4907 对齐（⚠ **必须写字面量** —— 写变量名会被探针读成那个变量名）。
- **实测**（mini，`measured_from 2026-10-26`）：入口层 **`SCHEDULED_OK`** · `writes_target_artifact=true` ·
  `required_python=3.11` · **`age_days=2.52`（= 数据真实年龄，不是 0）** · `generated_at=2026-10-23T22:44:45Z`（与源 revision 逐字相同）。
- ⚠ **连带解开的**：§9 声明行仍列着已完成的 #56 ⇒ `drifted=true` ⇒ **12 个变异层报 `BASELINE_NOT_GREEN`**
  ⇒ 移除 #56 ⇒ `drifted=false` ⇒ 上游红的 `test_summary_flags_convergence_drift` 随之转绿。
- **边界**：⚠ **日历层 6 个季度错位未改**（Spec 明写「日历层被修 ⇒ 本单需要第二次迭代」）· ⚠ **5 节残留的小节序号重复**未修
  · ⚠ **并发会话的 #56 完成记录里「projection publisher 每 300s 正常运行」那条不成立**
  （它写的是投影载荷，**不写 flat brief**）⇒ 本波补的正是这一条。
- **两机复验（2026-10-26）**：⚠⚠⚥ **推翻了一条本波自己刚写下的结论 ⇒ 已订正** —— MBP **有** zhixing-dashboard state root，
  **两台都判 `SCHEDULED_OK`**（mini 年龄 **2.56 天** / MBP **0.37 天**）；⚠ **不一致的是写方与读数口径**，不是判定
  （mini = omostation 物化器搬运 revision；MBP = `panorama-collect.py` 直接写）⇒ **两个年龄不可相减**（§5.105）。
- **另一个假活**：mini 的 `revision_id` 每 10 分钟变，**内容 `generated_at` 冻结在 2026-10-23T22:44:45Z**
  ⇒ 根因 = `com.omostation.zhixing-projection-fullrefresh` **exit 1**（`post_sync_alignment` / `checkout_or_child_dirty`）
  ⇒ ⚠ **本波不代改**（他人 dirty）⇒ ⇒ **解锁需 W0-5 窗口**。

## 2026-10-26（16:5x · UM870 双 14T 初始化 + 上架复检全绿 + WoL S5 定案）

- **双 14T 初始化完成**（用户拍板：旧 NTFS 数据弃掉、自定义分层）：机柜重布线后 `sdb` 现身（同款东芝 MG08，
  双盘均走 RTL9201 USB 盒；**本机无 SATA 控制器**结论维持）。`sda`→`/mnt/hdd-data`（13T 冷数据层，NFS 导出
  77.0/24）；`sdb`→`/mnt/pve/backup-hdd`（13T，`pvesm add` 只收 backup）→ **备份纵深 400G→13T，三点备份成形**。
  双 UUID 写 fstab（nofail）。执行波折：PVE 无 parted、USB 桥建 GPT 分区报 Invalid argument →
  **整盘 ext4 绕过分区表**（专用盘合法做法）。验证：`pvesm status` active、宿主写入测试、
  VM 101 NFS 实挂读写 200MB（14.9 MB/s，冷数据正常水平）。
- **上架复检全绿**：8/8 在线、VM 自启、worker ok×2、最高温 62°C；CPE 出口链复验（.1 通/管理面 200/双 VM
  出网 200/DNS ok）。**bot-23 强关重开后体检健康**（0 盘错误、负载 0.12）——之前挂死定案为一次性事件，持续观察。
- **WoL S5 定案**：OS 侧全部武装（5 bot tg3 + UM870 r8169，`Wake-on: g` + `wol-arm.service` 持久化）后
  S5 唤醒仍失败（bot-02 武装态实测）→ **BIOS 拦截**（ErP/Wake-on-LAN 未开）。S3 挂起唤醒不受影响（已实测）。
  待逐台接键盘改 BIOS，改一台验一台。

## 2026-10-26（#56 B1 bet 链路合并完成：机读出口修复 + 三读数并列）

- 触发：BET-Y2Q4-T10-268 执行并收口，omostation PR [#4890](https://github.com/starlink-awaken/omostation/pull/4890)
  全部 CI 通过后 squash 合入 `main`（`2b424ae9`）。
- 做法：修复 `bet-ledger list --json` 的 YAML date/datetime 序列化；Agent Brief 新增
  ledger / objective_coverage / value_proof 三读数并列层，逐行携带含义、出处、live、时效与可比性；
  Panorama 文档把退役 `panorama-dashboard-refresh` 订正为现行 republisher/fullrefresh 调度面。
- 实测：焦点测试 25 passed；ledger lint 564 bets / no errors；`py_compile` exit 0；workflow
  `20261025T233146Z-bet-execution-c8819b41` verify ok。`zhixing-projection-republisher`
  runs=2281、last exit code=0、interval=300s。
- 边界：三读数 `comparable_pair_count=0` 是诚实口径；value 轴 `NOT_PROVEN`。
  fullrefresh 因 `projects/omlxc` dirty 被 `checkout_or_child_dirty` 拒绝（exit 1），publisher
  推进到含 readings 合同的检出也属机器级部署面，本轮均不处理。
- 回写：`tasks/USER-ACTIONS.md` #56 已标完成并记录证据边界；本轮未变更 work-agent 业务源码、
  调度、LaunchAgent、服务或运行态。

## 2026-10-26（§5.103 复位跟进 2：同父级小节号唯一）

- 触发：§5.103 只机检章节号与推广规则号，「同一节内小节序号重复」仍停留在登记层。
- 实测开工前真实债：§5.39 有两个 ⑤；§5.44 有两个 ⑥；§5.60 的 ⑦ 与 ⑦.1 同级；§5.80 的 ⑥ 与 ⑥-2 同级。
  ③之二 / ③-2 / ⑥′ 这类续节按类型分型，不与小节本体判成重号。
- 做法：扩展 `audit_structure()`，以 H3 为章节根、H4/H5 为可编号小节，按作用域、圈号、编号类型分组；
  `duplicate_subsections` 进入 `summary` 和报告。真实文档复位上述 4 节并顺移受影响后续序号
  （合同测试 **259 → 268**）。
- 边界：③之二 / ③-2 等历史续节不改；§5.43 与 §5.80 的时间顺序错位不在本波重排；
  本机全量基线 2002 tests / 48 skipped / 1 failed，唯一失败仍是 `~/.kos/mini` 缺失的环境契约。
  本波只改文档、守卫、合同测试与登记；未变更业务源码、调度、LaunchAgent、服务或运行态。

## 2026-10-25（后续 · §5.103 复位跟进：规则重定义纳入漂移门禁）

- 触发：§5.103 已把规则号物理复位，但 `audit_structure()` 只把重定义放进报告层；
  合同测试钉住“零重复”，却没有区分历史豁免与新增重定义。
- 做法：`STRUCTURE_NUMBER_EXEMPTIONS` 显式登记真实历史第 31 版；
  `unregistered_duplicate_rules` 进入 `drifted`，未登记重定义会让
  `plan_coverage_probe --fail-on-plan-drift` 退出码 2。
- 报告同步区分历史豁免与未登记冲突；合同测试 257 → 259。
- 本轮只改守卫、合同测试与登记；未变更业务源码、调度、LaunchAgent、服务或运行态。

## 2026-10-25（后续 · §5.103 文档结构复位 ＋ 编号唯一性体检：重号是并发合入的常态，而它一直是静默的）

- 触发（两拨）：① 上游合并后留下两类结构债 —— §5.88 的 ⑤–⑧ 被误挂进 §5.94，
  且 `#48 版本漂移守卫` 与 `降级读数长成了声明` 都写成 §5.100；② 本方案 §5.101 刚合入，
  上游 PR #165 就把「#48 版本漂移守卫」也编号成 §5.100 ⇒ **文档里有两个 §5.100**（同日撞号第四次）。
- 实测（开工前）：**章节号重号 1 处**（两个 §5.100）· **推广规则号重号 9 组**
  （**7 组一号两义**：31 / 147 / 148 / 251 / 252 / 253 / 254 —— 两个不同的规则用同一个号；
  **2 组同文复制**：117 / 163）· **同一节内小节序号重复 7 节**（§5.39 / §5.43 / §5.44 / §5.60 / §5.80 / §5.94 / §5.100）。
- 为什么一直静默：`plan_coverage_probe.collect_section5_angles()` 是「号 ⇒ 内容」的字典
  ⇒ **重号必然被后者静默覆盖** ⇒ 没有任何一层会报它。
- **与上游撞题 ⇒ 解成【一份实现、两个出口】**：上游 PR #167 也写了「章节号重号」守卫
  ⇒ ⇒ ⚠ **两套并存 ⇒ 判定口径必然分叉** ⇒ ⇒ ✅ **以本波 `audit_structure()` 为唯一实现**，
  ⚠ **上游的 `audit_section5_duplicates()` 改为委托它**（⚠ **上游那 3 条合同测试原样通过**）
  ⇒ ⇒ ✅ **豁免表清零**（上游 PR #169 的决定：不再留后门）。
- **结构复位（本波比上游多走了一步）**：上游 PR #169 当时只做「标注式」复位 ——
  ⚠ **内容仍物理挂在 §5.94 ⇒ ④ 护栏那张表被劈成两半 ⇒ Markdown 渲染坏掉**
  ⇒ ⇒ ✅ **本波物理搬回** ⇒ **§5.88 = ①–⑧ · §5.94 = ①–⑤**。
- **编号复位**：**§5.100 = 降级读数**（先定义事实）· **§5.101 = B1** · **§5.102 = #48 守卫**
  ⇒ ⇒ ✅ **物理顺序也单调不减**（⚠ **上游 PR #169 的改号让顺序倒退了 ⇒ 本波一并修**）
  · 规则号：**后定义者改新号 258–264** ＋ **2 组同文复制改为引用**。
- 机检（扩展既有探针，§5.55 不新建探针）：`audit_structure()` 三条判据 ——
  **章节号唯一** · **推广规则号定义唯一**（定义点＝规则号独占一行，行内引用不算）·
  **相邻章节号不许倒退**（按数值比，不按字符串比）。只进报告层，不加退出码；
  **「零重复」由合同测试钉住**（合成文本注入式 ＋ 一条真仓断言 ⇒ CI 红了就是有人合进来了一个重号）。
- 变异验证 `s5103` 层 **5/5**（⚠ **S14 第一版是假抓住** —— 它让 `audit()` 整体抛 KeyError
  ⇒ harness 报的是【崩溃】不是【断言失败】⇒ 改成「体检没算但不崩」＋ 探针侧对缺失键用 `.get()`）。
- 发现（未代改）：**7 节的小节序号重复** · **「Studio 族」§5.88–§5.94 与本方案 §5.8x–§5.10x 撞号段**
  （同名不同物 ⇒ 只标注未改号）· **各探针登记的历史变异数今天跑不出来**。
- 只改仓内源码/测试/文档/台账；未变更调度、LaunchAgent、服务或运行态。

## 2026-10-25（后续 · §5.101 B1 口径归一的第一刀：并列必须自带可比性）

- 触发：§6 的 bet 台账里 **B1 = 口径归一**排第一，而 B1 门槛写「只读复核即可起草」⇒ 起草零批准。
- 只读复核（今天实测）：三个读数只有台账是活的（`ONE_LIVE_TWO_STATIC`）——
  台账 563 条 / done 554（`LIVE_YAML`）· 目标覆盖 441 / 438（`SNAPSHOT_JSON` · 停更 33.94 天）·
  七域 7 个（`HANDWRITTEN_MARKDOWN`）；**目标覆盖与台账同源**（不是独立读数）⇒ **可比的读数对 = 0**；
  台账机读出口 `BROKEN`（`json.dumps` 无 `default=` · 383 条 `done_at` 是 YAML date/datetime）；
  入口层 `NO_SCHEDULER`；日历层 `MARKDOWN_TABLE_IN_BLUEPRINT` · `DESYNCED` · `NOT_RESYNCED`（355 条 bet 记成 done）。
- 做法（不新建探针，扩展 `scripts/planning_probe.py`）：新增「并列」层 `readings.comparison` ——
  口径字典 `READING_MEANINGS` ＋ 三条机检判据（同源 ⇒ `NOT_COMPARABLE` / 不同义 ⇒ `ORTHOGONAL` / 同义且独立 ⇒ `COMPARABLE`）
  ＋ 每行带成色/出处/年龄/分子分母 ＋ `brief_block` 可直抄块（一份实现，两个去处）＋ 口径字典可注入。
- 合同测试 **57 → 78 项**（全部注入式）；变异 harness 新增 **`s5101` 层（11 点）⇒ 11/11 全被抓住**
  （⚠ **S03 第一轮漏网**：判据用真形状 ⇒ 真形状恰好也是 0 ⇒ 等价变异 ⇒ 补了注入形状下的断言）。
- 发现（未代改）：各探针登记的**历史变异数**（如 27/27）今天跑不出来 —— 仓史里只有 3 个与变异有关的文件 ⇒
  那批变异集在 §5.96 收编前只活在 `/tmp` ⇒ 本波只登记今天能重跑的数。
- 只改仓内源码/测试/文档/台账；**omostation 侧一行没动**（并发会话在改 `~/Workspace`）⇒ 三件事待点头 ⇒ USER-ACTIONS `#56`。

## 2026-10-25（后续 · §5.100 降级读数长成了声明）

- 触发：§5.99 合入后的两机复验里，mini 上 `compute_capability_probe` 报 DRIFTED、
  MBP 报 CONSISTENT ⇒ 同一份数据结论不同 ⇒ 查出来是**解释器差异**。
- 根因：mini 的 `/opt/homebrew/bin/python3.13` **有 `tomllib`、没有 `PyYAML`**
  ⇒ 四张 YAML 注册表整层 `NO_PYYAML` ⇒ **差集计算把它们当空集** ⇒ 少报 2 台
  （`one_place_assets` 16→18 / `coverage_gap_total` 22→24）
  ⇒ **而 §0.1 的声明恰好等于那个降级读数 ⇒ 假绿**（MBP 三个解释器都有 PyYAML ⇒ mini 专属）。
- 修法：选择器要求 `tomllib` **且** `yaml`；重启条件缺任一个就换；`summary` 增
  `reader_degraded` / `reader_degraded_registries`（读不到必须显式点名，不许静默）。
- 回填：§0.1 §4.4 的 mini 声明 **18/24 → 16/22**（完整读数）；§5.98 那两句订正就地标注作废。
- 合同测试 **84 → 91 项**；变异验证 **3/3 全被抓住**（选择器 / 重启条件 / 降级标记各一条）。
- 只改仓内源码/测试/文档/台账；未变更调度、LaunchAgent、服务或运行态。

## 2026-10-25（后续 · §5.98 opt-in实测与算力声明回填）

- 实测 10 个 §5.97 探针的 `--fail-on-declaration-drift`：mini 上 9/10 绿；
  `compute_capability` 按约定退出码 5 红，抓到 `one_place_assets 16→18`、
  `coverage_gap_total 22→24` 两条本机 MISMATCH。
- 权威方案 §0.1 的 mini 声明已回填为 18/24，并保留 MBP 16/22 既有声明，
  明确该侧仍需对机 opt-in 复测；§5.98 记录本轮验证与边界。
- 本轮只改文档/状态台账；只读探针未开启 `--probe-usability`，
  未访问未授权的 11 项资产，未变更调度、LaunchAgent、服务或运行态。
- 只读实测与回填复验已登记到 `reports/evidence/section-598/`。

## 2026-10-25（后续 · §5.99 尺子自己也要有尺子量）

- 实测：上游 §5.96 收编进仓的 `scripts/mutation_harness.py` **每一层都崩**
  （`NameError: name 'PROBE' is not defined`）⇒ ⇒ 「175 / 175」从来没人能复现过。
- 修法（设计一行未改）：模块级 `PROBE = None` ＋ `main()` 顶部 `global PROBE` ＋
  `one_mutation()` 三级解析（`rel` → `PROBE` → `PROBE_MAP[TARGET]` 结构兜底）；
  顺手清掉两处 `open()` 的 ResourceWarning。
- 新增 `tests/test_mutation_harness.py`（当前 **5 项**，**进 CI**）：作用域静态体检 ＋
  尺子能跑（最小夹具真跑 `one_mutation()`）＋ 锚点体检 ＋ 登记自洽。
- 堵了两处**假绿**：测试里赋 `PROBE` 会凭空创建那个全局（假绿 A）、
  夹具 import 不到会让 ImportError 冒充断言失败（假绿 B，§5.88「假抓住」同族）。
- 与并发那条工作线（#54 / PR #160）解成**单一真源**；本波章节号顺延为 **§5.99**。
- 只改仓内源码/测试/文档/台账；未变更调度、LaunchAgent、服务或运行态。

## 2026-10-25（后续 · §5.97 本机声明漂移红出口）

- 按 #54 裁决实现 `--fail-on-declaration-drift`：共享层只判本机 MISMATCH /
  本探针认领的方案自相矛盾；`other_machine` 与不可判不判红。
- 10 个已接第 14 面的探针接入 opt-in 红出口，退出码沿用各自现有编号；
  CI 不传开关，默认行为不变。未接第 14 面或明确禁门禁的探针不接。
- `AGENTS.md`、权威方案 §5.97 与 `tasks/USER-ACTIONS.md` #54 已同步。
- 全量基线 `1947 tests OK (skipped=47)`；`mutation_harness declared` 因局部
  `PROBE` 接线缺陷崩溃后已修复，复查 `10 / 10`。新增契约模块已接入 CI。
- 只改仓内源码/测试/文档/台账；未变更调度、LaunchAgent、服务或运行态。

## 2026-10-25（后续 · §5.96 变异 harness 收编）

- 按已授权 #55 方案，把仍存活的 `/tmp/mut_wave2.py` 收编为 `scripts/mutation_harness.py`，
  登记 `AGENTS.md` 路径契约与手动运行边界；**不接 CI**。
- `tasks/USER-ACTIONS.md` #55 标记完成并记录裁决；权威方案新增 §5.96。
- 收编时修掉 harness 的混合 CLI 解析缺陷；轻量抽查 `s588/S06` 基线全绿并按
  预期判据抓住，`1 / 1`；证据保留在 `reports/evidence/`。未运行部署层。
- 本波只改源码/文档/台账，未运行任何部署层变异，未改调度、LaunchAgent、服务或运行态。

## 2026-10-25（17:3x CST · PR #156 与 §5.95 合并重演）

- 将 §5.88 底片机检分支重新合入当前 `main`：保留 §0.1 机检列、续行体量对账、
  算力第 14 面和 `@mbp` 声明订正。
- 解决语义冲突：§5.88 的四条推广规则顺延为 255–258；PR #156 订正的
  `test_declared_vs_measured` 基线按当前实物改为 59 项。
- `plan_coverage_probe` 合同 235 → 245 项，`AGENTS.md` 登记同步为 245 项；
  集成分支定向与 `project_check` 全绿。未触碰运行态。

## 2026-10-25（17:1x CST · §5.95 非探针套件登记机检）

- 复核 §5.94 登记发现：`AGENTS.md` 写有 `tests.test_studio_maintenance` 当前 57 项，
  但 `plan_coverage_probe` 的声明解析只认识探针套件格式，该行实际无机检兜底。
- 新增 `tests.<module>` 独立声明通道：当前总数、类级子集、缺失模块/类与数值漂移都
  对照静态测试实物；`actual=null` 不许静默通过，正确总数不许遮住错误子集。
- `plan_coverage_probe` 合同 231 → 235 项；`AGENTS.md` 后续随 PR #156 重演同步为 245 项，
  权威方案新增 §5.95。本波只改源码/文档/测试，未触碰运行态。

## 2026-10-25（16:2x CST · §5.94 fresh all双manifest收口）

- 复核 §5.93 消费链发现：`install-monitor.py --only all` 只接收一个 manifest 并同时交给
  health/snapshot；两个精确集合互斥，实际 fresh 工作流必然缺键或多余键。
- 新增 `--reviewed-snapshot-source-manifest`；`--only all` 携带 fresh manifest 时必须提供
  snapshot 专用 manifest。非法组合、非对象 JSON 和 manifest 错配都在任何安装写入前拒绝。
- 两个 plan 先全部预检，全部有效后才安装；错误组合零文件变化。同步更新
  `docs/STUDIO_MAINTENANCE.md`，并把 §5.88–§5.94 演进链补进权威方案。
- `tests.test_studio_maintenance` 53 → 57 项全绿；本波只改源码/文档/测试，
  未构建 release、未部署、未重载、未触碰运行态。

## 2026-10-25（15:4x CST · §5.93 exact release 补写审阅 manifest）

- 复核 §5.90 断点：同一 exact release 只在首次构建时生成 caller 审阅 manifest；若该 manifest
  被消费后消失，重新触发同一 builder 仍会要求审阅却没有任何可审阅落盘物。
- `build-release.py` 现允许既有 exact release 补写缺失的 requested review manifest：
  不覆盖 release 文件，不覆盖已有 manifest；补写前复验源读取一致，失败删除半写 manifest。
- 新 release 分支改为 fail-closed：审阅 manifest 写失败无 target；copy 校验失败整体回滚 target。
- 新增 8 项 builder/行动页合同，并把旧“copy 失败留盘”断言订正为整体回滚契约。
  `tests.test_studio_maintenance` 50 → 53 项全绿。未部署、未重载、未触碰运行态。

## 2026-10-25（15:1x CST · §5.92 行动页过期条目判红）

- 将 `plan_coverage_probe` 的 `done_listed` 从“只报告”升级为行动页门禁判红：
  判定、报告、退出码 2 摘要都携带具体编号，避免行动入口保留已完成待办。
- 修正编号扫描边界：只把 `USER-ACTIONS.md` 声明行作为 §9 入口；
  刷新历史中的关闭记录不再被误当成现役条目。
- `plan_coverage_probe` 合同 228 → 231；本波只改源码/文档与测试，无运行态变更。

## 2026-10-25（14:2x CST · §5.91 release路径symlink前置守卫）

- 复核 §5.90 时发现 release builder 的既有 symlink 祖先检查只覆盖 apply 写入前，
  已存在的目标 release symlink 或 staging 根 symlink 在 dry-run 中会表现为普通计划路径。
- 将两项检查提前到 dirty 判定和读源前：release 目标或 staging 根本身是 symlink 即拒绝；
  dry-run 与 apply 共用同一条 fail-closed 路径。
- 新增 4 项 builder 合同（apply 与 dry-run 各覆盖 release/staging symlink），
  并通过移除守卫的 2/2 变异验证确认测试能抓住旧缺陷；未部署、未重载、未触碰运行态。

## 2026-10-25（13:4x CST · §5.90 builder 生成精确审阅子集）

- 补齐 §5.89 后的使用断点：release builder 现支持 `--review-for health|snapshot`，
  分别生成 fresh installer 要求的精确 manifest——health 3 文件、snapshot 1 文件；
  不带参数仍生成 6 文件全集，旧流程不变。
- 同一 release 允许追加生成不同审阅子集：已有 release 必须逐字节等于当前 Git HEAD；
  同名 manifest 仍拒绝覆盖。未知 `--review-for` 在读源和写路径前拒绝。
- 新增 2 项 builder 合同，维护套件 41/41；未部署、未重载、未触碰运行态。

## 2026-10-25（13:09 CST · §5.89 fresh release manifest 精确集合守卫）

- 复核 §5.80/#51 时发现 release builder 与 fresh installer 的合同断点：builder 产出
  6 文件全集，而 fresh health 只消费 3 个文件。旧合同只按“包含所需键”校验，调用者若直接传
  全集虽能通过，但会把未审阅的 snapshot/installer/agent_support 键伪装成已审阅上下文。
- `install-monitor.py` 的 fresh 路径收紧为 manifest 必须精确等于当前操作所需集合：
  health 只接受 `health.py` / `studio_config.py` / `config/studio.json`；snapshot 只接受
  `snapshot.py`。校验在读取 release 文件前 fail-closed；existing 维护路径不受影响。
- 新增 3 项合同：精确子集可规划；builder 全集拒绝且零文件写入；snapshot 不许复用 health
  manifest。维护套件 39/39，全量 `python3.13` 1900 tests / 47 skipped 全绿；无运行态变更。

## 2026-10-25（09:13 CST · §5.88 release builder 候选 + 测试夹具可移植性修复）

- 新增 `ops/studio/build-release.py` 候选工具：默认 dry-run 只读 Git HEAD 下 6 份源文件并输出
  SHA256；`--apply` 只新建暂存目录与 caller 审阅 manifest，拒绝 dirty checkout、既有 release、
  symlink source、安装区内 source，不部署、不重载、不创建或修改 LaunchAgent。
- 修复既有测试夹具的 PyYAML 环境耦合：`goal_vision_probe.audit_ledger` 改经 `_load_yaml()`，
  相关测试改用 dict fixture，并新增“PyYAML 缺失 ⇒ `readable=False` 且不出现计数键”合同。
  台账解析前显式读取真实普通文件，避免只靠 mock 隐藏读取路径。
- 订正方案 §4.9 与 §7 的不可接计数：4 行不可接 → 3 行不可接，§4.9 补引 §5.87。
  3 行仍需用户拍板：每日闭环红任务数 / 重算成本 / 决策通道数。
- 验证边界：MBP 本机 `python3.13` 全量 1897 tests / 47 skipped 全绿（本机缺 PyYAML 的 47 项
  为按设计跳过，CI 会覆盖部分）；`project_check` 与 `plan_coverage_probe --fail-on-plan-drift`
  均通过。当前 release builder 只是源码候选，未构建机器 release，未安装或切换任何运行态。

## 2026-10-25（08:4x CST · §5.87 统一召回入口闭环）

- [PR #144](https://github.com/starlink-awaken/work-agent/pull/144) 已 squash 合入 `main`，
  合并提交 `a87dabe1378480641648a9d8f5b5e66b1322fbe4`；合并前 CI 2/2 `project-check` 通过，
  GitHub 合并状态 `CLEAN`。
- `memory_layer_probe` 新增 `entries` 段与 `--mode entries`，把 kos / gbrain / cockpit / funes
  四个召回入口的「有燃料」判定统一为同一路布尔尺子，并区分 `HAS_FUEL` / `NO_FUEL` /
  `NO_STORAGE` / `UNRESOLVABLE`；新增 `memory.recall_registered_entries` 与
  `memory.recall_fueled_entries` 两条机检指标。
- 复验边界：mini 注册 4、有燃料 1（kos 空壳，funes / gbrain 落点不在）；
  MBP 注册 4、有燃料 4。方案 §7 中「统一召回入口数」从不可接转为已接，
  §7 覆盖率记录为已接 25 / 不可接 3。
- 护栏：`test_memory_layer_probe` 82 → 96，`test_declared_vs_measured` 57 → 58，
  `test_plan_coverage_probe` 227 → 228；方案记录的全量基线为 1888 项通过（skipped=7）。

## 2026-10-25（00:3x CST · 第 14 面：本机读数 vs 方案声明 ＋ 三个自造的假绿/假红当场堵掉）

- ⚠⚠⚥ **§7 度量表的「现在」列一直是手写的** —— 一个数都机检不到 ⇒ ⇒ ✅ **探针第 14 面**
  （`model_gateway_probe` 的 `declared_vs_measured`）：声明写法 ＝ 〔机检 `指标路径=值` @机器〕，
  指标路径走**白名单**（`route_table.models` / `.placements` / `.backends`），
  **三态**（`MATCH` / `MISMATCH`＝同机不一致⇒判红 / `UNVERIFIABLE`＝不可判），
  **别台的声明 ⇒ 本机不可判**、**跨机差异 ⇒ 只报不判红**、
  **fleet 模式下路由表是对机读的 ⇒ 比错了对象 ⇒ 不可判**，
  **声明只从当前口径区（§0.1 / §7）读**（§5.x 是过程记录 ⇒ 不参与核对）。
- ⚠⚠⚥ **实测打脸：两机的 `config.toml` 从来不是同一份**（`measured_from 2026-10-25T00:0xZ`）：
  mini `3520842d…`（**28 模型 / 33 落点 / 6 端点**）· MBP `d5b387d0…`（**21 / 26 / 6**）
  ⇒ ⇒ ⚠ **mini 多 7 个模型 ＋ 一整段 `policies`**（MBP 的 `policies` 是空的）
  ⇒ ⇒ ⚠⚠ **但「回环落点的节点名在两份里都写死成 `mbp-m5-max-128g-*`」这个根因仍成立**
  （**mini 22 条全错 / MBP 0 条错**，差 4 条 ＝ mini 独有的那 4 条回环落点）
  ⇒ ⇒ ✅ **`#45` 的两条路仍成立**（① 拆两份配置 ② 配置加机器维度）
  **＋ 多出第三条更省事的路 ③′**（清掉 mini 那 7 条「为迁就探针而加的」条目
  ＋ 让探针真正认本地控制 ⇒ 两机配置就一致 ⇒ 「拆两份配置」也许就不必了）
  ⇒ ⇒ ⚠ **那 7 条像是「§5.69/§5.72 的 7 条探针假红被用【改事实】而不是【改尺子】处理掉了」**
  ⇒ ⇒ ⚠⚠ **§5.80 ③-2 的「逐字节相同」前提已腐 ⇒ 已登记撤回（3 条）**（动运行时 ⇒ 仍要点头）。
- ⚠⚠⚥ **本波自造、并当场堵掉的三个假绿/假红**：
  ① ⚠ **撤回检查扩到 §0.1 时用的是 `re.search(start + '.*?(?=' + end + ')')`**
  ⇒ **终点锚点找不到 ⇒ 那一区被静默跳过**（而 detail 仍写「四区都扫过」）
  ⇒ ⇒ ✅ 现在分成**「不存在 / 切不干净 / 扫过了」**三态（切不干净 ⇒ 不可判，不许报「没有残留」）；
  ② ⚠ **文档里讲解登记语法的那一行被自己当成了登记** ⇒ **空关键词 ⇒ 关键词是一个空格
  ⇒ 一个空格匹配整个文档 ⇒ 假红 ⇒ 护栏 exit 2** ⇒ ⇒ ✅ **登记必须【独占一行】**；
  ③ ⚠ **第 14 面讲解声明写法的那句示例被自己当成了声明** ⇒ **mini 的 3 条被数成 6 条**
  ⇒ ⇒ ⚠ **若示例里写的是过期数字就是直接假红** ⇒ ⇒ ✅ **声明只从当前口径区读**。
  ⇒ ⇒ ⚠ **三者是同一个病的三次露头：靠标记驱动的机制，不能把讲解自己机制的文字当输入**
  ⇒ ⇒ **推广规则 217–222**。
- ✅ **护栏**：`plan_coverage_probe` **198 项**（185 → 198）· `model_gateway_probe` **404 项**（384 → 404）
  · 变异 **撤回检查层 R01–R28 共 28/28 ＋ 第 14 面层 X01–X21 共 21/21
  ＋ 底片体量层 S01–S07 共 7/7 ＋ 部署漂移层 D01–D26 共 26/26**
  · 全量 **1770 OK (skipped=7)** · 三个护栏 exit 0（PR 136 已 squash 合并 `9caf5f7`）。

## 2026-10-24（23:5x CST · 发布/固定链路的真实约束 ＋「一页底片」有了上限）

- ⚠⚠⚥ **探针要挂进调度，`#48` 那条路比原先写的多一个前置**（源码逐条核，`measured_from 2026-10-24T23:4xZ`）：
  ① ⚠ **`install-monitor.py --replace` 换不了 pin** —— 已有 plist 时 `plan_agent()` 走 `mode='existing'`，
  传了不同的 `--script-root` ⇒ **`raise ValueError('Maintenance does not replace the installed script root')`**；
  不传时**沿用旧 argv** ⇒ ⇒ **要么先卸载旧 monitor（就变成 fresh 路径 ⇒ manifest 变成必需）**，
  要么**给安装器加「重指向」能力**；
  ② ⚠ **manifest 的 `required` 只有 3 个文件**（`ops/studio/<suffix>.py` ＋ health 的 `studio_config.py`
  ＋ `config/studio.json`）⇒ ⇒ **探针根本不在被校验清单里** ⇒ 「补探针的 sha256」**补了也不会被校验**；
  ③ ⚠ **仓库里没有构建 release 的工具**（`release_root()` 要求目录名是 12–40 位十六进制）
  ⇒ ⇒ **步 1 需要新增一条「发布器」**，不是复制文件。
  ⇒ ⇒ **结论：步 2 与步 3 是同一条路上的连续动作，不是可选的两步**；**改运行时仍需授权 + 窗口**。
- ⚠⚠⚥ **「一页底片」早就不是一页了**（`measured_from 2026-10-24T23:4xZ`）：§0.1 的读数列合计
  **11,066 字符**（模型那一行独占 **5,460 / 19 个分句**）⇒ **病根是「就地追加」**（每波都把订正史
  塞进同一个表格单元 ⇒ **§5.x 的过程记录跑进了「当前口径区」**）⇒ ⇒ ✅ **十行重写 ⇒ 3,696 字符
  （压到 33%）**，判定列 10/10 原样；⇒ ⇒ ✅ **「一页」从此有可机检的上限**
  （`SHEET_ROW_MAX_CHARS = 420`，超了判红并进退出码 2）⇒ ⇒ **护栏**：`plan_coverage_probe` **185 项**
  （178 → 185）· 变异 **7/7** · 全量 **1737 OK** · 三个护栏 exit 0（PR 135 已 squash 合并 `48d2c9c`）。
- ⚠⚠ **两机的已装运行时仍是最新**（探针第 13 面 · `measured_from 2026-10-24T23:1xZ`）：**mini 与 MBP
  均 5/5 逐特征在位**（PR 104/105/106/107）· 缺 0 · 不可判 0。

## 2026-10-24（23:2x CST · 部署漂移判据升级为行为级 —— 抓到「动态探测一直是死代码」）

- **两机部署漂移读数**（探针第 13 面 · `measured_from 2026-10-24T23:1xZ`）：**mini 与 MBP 均 `OK`，
  逐特征 5/5 在位**（PR 104/105/106/107 全在位）· 缺 0 · 不可判 0 ⇒ ⇒ **`#47` 内存守卫病两台机都治了**。
- ⚠⚠⚠ **判据升级后抓到的一个一直存在的 bug**（`7b4e0b8` 已修）：探针里「自己找 Python 版本」那段
  **只往上退了两层** ⇒ 退到「版本目录自己身上」⇒ `glob` 永远为空 ⇒ ⇒ **动态探测从来没生效过**，
  真机上靠「回落原路径」蒙对（⇒ **假绿**）⇒ ⇒ **若 uv 真换 Python 版本，会报成「这台机没装 omlxc」**。
  ✅ 改为**向上逐层找**装着 `python*` 的祖先目录（不依赖层数）＋ **按版本号排序**（字典序里
  `python3.9` > `python3.14`）＋ 只接受「真的装着这个包」的候选。
- ✅ **真机复验**：故意注入过期的版本号 `python3.9` ⇒ **动态探到真的 `python3.13`** ⇒ `READ` ＋ 5/5 在位
  （⚠ 修好之前这一步会判成「没装」）。
- ⚠⚠⚠ **另查出三条既有测试「因为错误的原因而通过」**：它们把「一个特征」直接当特征清单传进去
  ⇒ 函数迭代的是那个元组的元素（几个字符串）⇒ 走的是另一条判据 ⇒ 从没测过自己声称的那半条。
  ⇒ ⇒ **「有合同测试」不等于「判据是对的」**。
- **护栏**：`model_gateway_probe` **384 项**（370 → 384）· `plan_coverage_probe` **178 项**（176 → 178）·
  变异 **26/26 ＋ 14/14 全被抓住**（各三轮）· 代表点用**整模块 / 全量套件**复核 **4/4 ＋ 2/2** ·
  全量基线 **1730 OK (skipped=7)** · 三个护栏 exit 0（PR 134 已 squash 合并）。
- ⚠ **边界**：探针第 13 面**仍不在任何调度里**（与 `#48` 同病）⇒ ⇒ **改调度/运行时仍需授权**。

## 2026-10-24（21:1x CST · omlxc PR #107 运行时部署与加载验收）

- 部署完成：mini 上 `~/Workspace/projects/omlxc` 位于合并提交 `dff3abf`；`uv tool install --force .`
  重建 `omlxc` tool，安装包内 `composition.py` 与生产源码 SHA 均为
  `35012818ae250ad09a5de647ba4062a018ce14a483399a49a0437e464dafc8a0`。daemon 从旧 PID 115
  确认重启为新 PID 94839，进程解释器指向新 tool venv；daemon 日志调用栈也命中新版行号。
- **健康**：重启后 `omlxc status` / `doctor` 均 `ready`，`degraded=false`，无 warning。
  `models list` 实测 28 模型：21 fresh、21 authorized、7 available/ready、0 loaded。
  `doctor --direct` 仍 degraded，属于既有库存漂移与 macmini / y7000p 只读探测失败；
  omlx_app 后端本身健康。
- **守卫运行验收**：显式加载 `google/gemma-4-e2b` 成功，10 秒内从 `available=true, loaded=false,
  ready=true` 变为 `available=true, loaded=true, ready=true`；job `d8b6592267bf412c885ceb9f3c528377`
  `succeeded`。随后显式卸载恢复 `loaded=false`；job `c5bd79a933294b65b8369bb8b6c1ca23`
  `succeeded`。oMLX App health 显示卸载后 `loaded_count=0`。
- **非本轮缺陷留痕**：尝试加载 `qwen3.8-27b-splash` 落在 `mbp-m5-max-128g-lm_studio`，
  job 在 0.2 进度处失败，错误码 `unsupported`；源码显示该路径依赖 LM Studio `lms` 控制面，
  当前配置未启用本地控制。此为该后端加载通道配置/能力问题，不是 PR #107 内存守卫拒绝；
  相关 job `7b95743b89344ff7b74fbd0c06865132` 保留作证据，后续单独处置。

## 2026-10-24（19:1x CST · omlxc 内存守卫物理容量 + KV cache 闭环）

- 修复已通过 [omlxc PR #107](https://github.com/starlink-awaken/omostation-omlxc/pull/107)
  squash 合入 main，合并提交 `dff3abfe8fddab7ebed55c98543f9cd5e41f2f9d`。守卫改为读取本机
  物理内存（macOS / Linux），远端使用 `nodes[].memory_gb`，并按后端聚合已加载/未加载模型的
  权重与 KV cache 预算。
- 过程中定位到 CI 失败的真实根因：`OMLXC_MEMORY_GUARD_CAPACITY_GB` 会被配置加载器按
  `OMLXC_` 业务环境配置校验，导致 5 条 CLI/config 测试失败。已迁移为测试专用
  `OMLX_TEST_MEMORY_GUARD_CAPACITY_GB`，CI 继续通过 pytest option 注入 `128`。
- **验证**：修复分支本地全量 `pytest` **1325 passed / 1 skipped / 1 deselected**，
  `ruff check` clean，`pyright` **0 errors**；PR CI **4/4 pass**。
- **部署边界**：`~/Workspace/projects/omlxc` 已快进至 `dff3abf`，仅表示生产源码同步；
  本轮未重建 uv tool、未重启 daemon、未执行现网运行时验收。远端修复分支已删除，本地分支与
  `~/Project/omlxc-memory-guard-20261024` worktree 已清理。

## 2026-10-24（17:5x CST · P1 rerank 503 本地 MLX wiring 闭环）

- 根因确认：`build_production_daemon()` 从未注入 `reranker`，导致 `/api/v1/rerank` 恒定返回
  `reranker_unset` 并被 API 层压成 E300 / 503。旧实现还依赖 SentenceTransformers 下载模型，
  与本地离线权重不可用。修复已通过 [omlxc PR #106](https://github.com/starlink-awaken/omostation-omlxc/pull/106)
  squash 合入 main，合并提交 `f2b8176e97f8a8e57e428f408b6078e1846f2ffb`，远端修复分支已删除。
- 变更：daemon 默认注入 `LocalReranker(RerankEngine())`；重写 `RerankEngine` 使用本地
  `BAAI-bge-reranker-v2-m3-mlx-fp16` 与 `mlx_lm.load()`；完整分数透传；未配置 reranker 返回
  400 `unsupported_feature`，真实失败保留 503 E300；`mlx` / `mlx-lm` 放入 optional extra。
- **验证**：`ruff check`、`pyright` 0 errors；contract / TUI / unit 1165 passed / 1 skipped；
  adapter 281 passed；integration 120 tests 分片全部通过。本地 direct rerank smoke 返回
  `mlx-local`、top-1 正确、19.71ms（预算 30ms）。隔离 daemon UDS E2E 和合并后现网 UDS E2E
  均返回 HTTP 200，分数 `3.076 / -9.0689`。
- **部署**：`~/Workspace/projects/omlxc` 快进到 `f2b8176`；uv tool 从源码强制重建后向 tool venv
  补装 `mlx 0.32.4` / `mlx-lm 0.31.3`（`uv tool install` 不支持 extra）；daemon 确认重启后
  `/api/v1/health` 200 / ready，`omlxc status --json` ready 且无 warning。
- `doctor --direct` 仍 degraded 属既有库存声明与远端探测问题：omlx_app 8 条 placement、MBP LM Studio 1 条、
  MBP Ollama 2 条不 served；mini Ollama、y7000p LM Studio、mini LM Studio read-only probe failed。
  P2 D1 软链仍待创建窗口。

## 2026-10-24（15:5x CST · mini · oMLX App probe 401 源码修复与落地验证）

- oMLX App 只发过管理面登录，数据面模型库存与探针请求未带 `credential_ref`，导致 omlx_app 12 个落点 stale。
  修复已通过 [omlxc PR #105](https://github.com/starlink-awaken/omostation-omlxc/pull/105) squash 合入 main，
  合并提交 `5551fd21c1fd25b9127be016236cf814767b3948`。变更覆盖：Keychain Bearer 注入、组合层转发、
  Keychain 解析失败 fail-closed 且不回显错误细节。
- **验证**：本地目标测试 64 passed；全量 `pytest` 1315 passed / 1 skipped；`pyright` 0 errors；
  CI 4/4 pass。`~/Workspace/projects/omlxc` 快进至 `5551fd2` 后强制重建 uv tool；已装包内源码确认包含
  `_credential_header` 与 `credential_ref=backend.credential_ref`。
- 活配置已在 `config.toml.pre-credential-20261024T155807` 备份后加入
  `credential_ref = "keychain://omlx-api-key/xiamingxing"`；schema valid；daemon 经确认重启后 healthy。
  实测 `omlxc models list`：28 模型，21 fresh / 21 authorized / 10 available；
  omlx_app 后端 **12/12 fresh、0 stale、12/12 authorized、4 available/loaded/ready**。
- doctor `--direct` 判定 degraded 属预期的库存差异与远端探测失败，不是本轮 401：omlx_app 8 条 placement
  指向 App 当前不 served 的模型；MBP LM Studio 1 条；MBP Ollama 2 条；mini Ollama、y7000p LM Studio、
  mini LM Studio 探测失败。rerank 503 与 D1 软链仍为遗留事项。

## 2026-10-23（17:2x · 出口切换完成：舰队出网改走随身 WiFi 蜂窝）

- **P0 #14 关闭**：CPE-S01 LAN 改 `192.168.77.1` 入交换机 → `wisp-cutover.sh --apply`（快照+fw 备份先行）
  → 双 VM 网关/DNS 切 `.1` → 每日闭环重跑 **3/3 全绿**、出网 200、NTP 正常。出站策略落为方案 A
  （入站收紧/出站开放），防火墙备份与快照回滚点在位。
- 切换中修掉一个脚本缺陷：`--nameserver` 逗号串被 cloud-init 渲染成单字符串 → netplan malformed →
  VM 无默认路由；两台 VM 已改手工 netplan 并禁用 cloud-init 网络管理。
- **bot-05 定案：适配器坏（与 bot-04 对调后稳定），机器健康**；bot-04 现用嫌疑适配器，引擎盯防。
- **WoL 实测通过**（bot-01 挂起→魔术包→5 秒唤醒，uptime 连续）；`on_critical=sleep` 前置达成。
- 备份同步 plist 加 `StartInterval=21600` 兜底（今早日历任务因 MBP 关机被静默跳过，已补跑）。
- 引擎双 attach 假告警已修（关 CPE WiFi 后 8/8 在线）；MBP pf 残留清理待 sudo（不阻塞）；
  第二块 14T 盘主板无 SATA 口、USB 总线不可见，等用户确认接法。本轮改动待提交（C4）。


## 2026-10-23（11:10 · bot-05「反复掉线」定性为 CHECK 约束事故，已修）

- 昨夜 18 条掉线/恢复告警全是软件故障：`71c12c8` 把 bot-05 改 `type=infra` 但 DB 旧 CHECK 不认 →
  upsert 每周期失败 → 健康节点被异常分支反复标离线 → 翻转告警刷屏。机器本身稳（uptime 18h+）。
- 修复：`_migrate_nodes_type_infra` 重建 `nodes` 表（数据/在线态保留、幂等）；健康循环把「检查失败」与
  「落库失败」分开，落库失败只记日志不改判在线态。新增回归测试 6/6，相关套件全绿。
- 服务重启后迁移自动执行，快照 8/8 在线，告警停止。未动项：探针套件本机预存红（与 CI 环境差异，非本轮引入）。

## 2026-10-23（接手执行 · W0-7 运行时止血 + W0-5 只读复核留痕）

- **W1 步骤 3 部署验收完成**：PR [#222](https://github.com/starlink-awaken/omostation-omo/pull/222)
  已合并为 `6931229`。生产源码由并发部署把 `cell_state.py` / `cell_memory_network.py` /
  `cell_governance.py` / 新合同测试摆到 origin/main 同一 blob；`voice_bridge.py` 仍有一处
  部署侧差异，不影响 Agent Cell 状态根。生产树本轮只做只读校验，未同步、未 reset、
  未清理其既有 dirty；dirty 随并发会话从 18 增至 24。
  直接解析三个写点均落在 `~/Workspace/.omo/state/agent-cell/...`；
  `agent_cell_probe --fail-on-path-divergence` 由退出 5 转为 **0**，输出
  「写方与读方同一目录」。liveness 权威判定仍为 `RUNTIME_ZERO`：写方与读方各有
  3 个 cell，但剔冒烟后均为 0，2 条 role 也全是 smoke；这不是部署失败，而是
  读数链路接通后的正确现状。W1 剩余前置仍是 W0-5：`~/Workspace` 需 owner 收尾
  后回到干净 main，采集器才能刷新 `agent-brief.json`。

- **W1 步骤 3「状态目录收敛」已完成候选并通过 CI**：在 `omo` 的独立 worktree 建立
  `fix/agent-cell-state-root-convergence`，把 `cell_state.py`、`cell_memory_network.py`、
  `cell_governance.py` 的 Agent Cell 写面统一改为调用时解析
  `omo_paths.state_root() / .omo/state/agent-cell/...`；未声明 profile 时落在
  `~/Workspace`，与采集器读方同址，声明 `OMOSTATION_STATE_ROOT` 时仍可隔离。
  新增 resolver 落点合同测试；`work-agent` 探针合同同步识别新 resolver。
  本地定向 **170 passed**（AGE-v2、resident state-root、scenario），
  `agent_cell_probe` 合同 **57 passed**，`project_check` 61 tasks passed；
  PR [#222](https://github.com/starlink-awaken/omostation-omo/pull/222) 的
  lint / test / test-cov **全绿**。
  **边界**：生产主树 `~/Workspace/projects/omo` 仍是旧路径和 22 条既有 dirty；
  当前探针仍正确退出 5（分叉）。未合并 PR、未同步生产主树、未触发 Broker。
- **W1 步骤 3 已获用户授权合并并完成生产源码面切换**：PR #222 squash merge 为
  `6931229`，远端分支已删除；生产 `omo` 主树只 checkout 四个收敛文件
  （`cell_state.py` / `cell_memory_network.py` / `cell_governance.py` +
  新合同测试），既有的其他 dirty 全部保留、未 reset/clean。生产源码实测推导
  到 `~/Workspace/.omo/state/agent-cell`；探针
  `--fail-on-path-divergence` 从退出码 5 变为 **0**，输出「写方与读方同一目录」。
  生产主树 dirty 由 **18 → 24**，新增 4 条即本次有意 checkout 的收敛文件；
  目标 AGE-v2 测试 **58 passed**。`tests/unit/test_omo_resident_state_root.py` 的
  1 个失败来自另一会话已改的 `resident.__all__` / Action Desk 卡片导出，非本轮收敛改动。
  仍未做：Workspace 根仓回到干净 main（W0-5）、`panorama-collect.py` 刷新读数。

- **W1 第 1 步「真实目录跑 verifier」已完成并二次复核**：`~/Workspace` 内用
  `/opt/homebrew/bin/python3` 依次执行 `bin/ssot/agent-cell-pool-live-smoke.py --json` 与
  `bin/ssot/agent-cell-semantic-smoke.py --json`，两次均 `ok: true` 且
  `external_side_effects: none`、`value_claim: NOT_PROVEN`；本轮新 cell 为
  `cell-f9cb6db8aac5`，semantic run 为 `semantic-smoke-20261022T225158Z-a71b43e72c`。
  产物写入 `~/Workspace/.omo/state/agent-cell/`（已被 `~/Workspace/.gitignore` 忽略）；
  前后 `git status --porcelain` 均为 **42 条**，本轮零污染。
- **W1 读数链路探针二次复核**：`scripts/agent_cell_probe.py` 确认
  `agent-brief.json` 仍为 2026-09-21（过期 754.41 小时）；采集器继续 fail-closed，
  原因仍是 HEAD `4602ddb9` 落后 origin/main 126 commit 且工作区不干净。读方有
  2 个 cell / 2 条 persistent role，但按 schema 剔冒烟后全为 smoke；运行时写方
  `projects/omo/.omo/state/agent-cell/cell_states.json` 存在且为空对象。liveness
  权威判定仍是 `RUNTIME_ZERO`（真 0），同时确认运行时写方与采集器读方状态目录分叉，
  因此即使 W0-5 解除，运行时真实 cell 目前也不会进入读数链路。
- **验证**：`tests/test_agent_cell_probe.py` 在 `/opt/homebrew/bin/python3` 下
  **56 passed**；`scripts/project_check.py` 输出
  `PROJECT_CHECK_PASSED: 61 candidate tasks`。未改 `~/Workspace` 业务文件、未同步、
  未启动 Broker claim、未收敛状态目录。

- **W0-7 已获当次授权并执行**（mini `100.74.244.58`）：
  先 `lms unload swift-1.5-qwen3.8-27b-splash`，确认该模型未驻留、无内存释放；
  再 `lms unload qwen3.6-35b-a3b-splash`，释放约 **26.8 GB RAM**，free pages 由约 **1.6M 升到约 2.7M**；
  最后 `launchctl kickstart -k` 重启 `omlx-server`，旧 PID **12527 → 新 PID 96432**，`127.0.0.1:8000` 恢复监听。
  **前后实测**：swap 由 **4.6 GB 降至 1.0 GB**，free RAM 约 **54 GB**；`lms ps` 返回 `[]`（零模型驻留）。
  LM Studio app（PID 1166）仍运行但 server 状态 OFF；本次未删除任何 pid 文件、未改判活逻辑。
  ⇒ 已消除 W1 Broker 宿主的即时换页风险；「路由表端点可连率 > 0」与探端口判活改造仍属后续验收。
- **W0-5 只读复核已执行**（权威 `~/Workspace`，未写入）：
  HEAD 仍为 **`4602ddb9`**，dirty 实测 **43 条**（41 个常规路径 + 2 条 submodule），无 `index.lock`，
  全 Git 引用仍未发现 accepted Parser Spec 文件名；`origin/main` 落后 **126 commits**。
  结论与既往写入阻塞记录一致：不执行 sync/reset/选择性复制，不启动 Broker claim；
  仍需 owner 收尾与 integration 维护者核定整仓同步窗口。
- **五件口径类（#19/#33/#34/#35/#36）**：方案 §5.33 已把「代拍板」与「执行/进度」分离，
  `tasks/USER-ACTIONS.md` 对应勾选框按其规则继续保持 `- [ ]`，不因拍板完成而勾选。
- **W0-3 / W0-4 本轮已确认完成**（local-ops）：双轨事实表写入与门禁有效性已复核。
  全量 pytest 发现的 9 个失败为 `tests/test_secret_guard.py` 顶层污染 `HOME` 导致的测试缺陷；
  已在 secret-guard 模块加载后恢复原 `HOME`。最小改动只落在该测试文件，不改业务代码。
  实测：全量 pytest **885 passed / 12 skipped**（另 579 subtests passed），
  生产门禁 `bin/test-all` **26/26 green**，快照 `~/.local/share/local-ops/test-all/latest.json` 已更新。
- **W0-8 零授权部分本轮确认完成**（work-agent）：daily jobs 预算自洽，payload 120s ≥
  weather 声明 100s，curl timeout 180s > 120s；相关脚本与测试文件均已存在并已纳入方案 §5.3。

## 2026-10-22（22:20 CST · W0-1 + W0-2 落地：AGENTS.md 运行契约登记 + 资产注册表对账）

- **W0-1 已完成**：`AGENTS.md` 加「本文描述的是哪台机器」双机对照表 ＋ 新增 `## 运行契约登记` 表（**18 条**，
  路径 → 主机归属 → mini 上是否存在）＋ `scripts/mini_inventory.sh` 扩展（LaunchAgent / cron / 契约标记 /
  SSH 可达性）＋ 新增 `tests/test_agents_md_contracts.py`（10 项，**已接 CI**，**变异测试 5/5 全被抓**）。
  **取证结论**：AGENTS.md 描述的是 **MBP 原址**环境 —— 那些契约在 MBP 上全部真实存在，
  在 mini 上一个都不存在（`com.localbrain.*` 0 个、`um870` 别名根本不在 `~/.ssh/config`、
  `~/.localbrain-*` / `~/Results/localbrain/` / `/tmp/localbrain-*.log` 全无、`.secrets/` 少一个文件）。
  **修法不是加快照（快照必腐），而是让运行态指向命令、让路径必须登记。**
- **W0-2 已完成（按订正后执行）**：**方案本身写错了三处**，执行时读 `fleet_observe.py` 的 `registry_errors()`
  才发现 —— ①「补 5 台 bot」错：bot 池**已登记**在 `ops_config.json` 的 `bots_fleet`（单位域采集清单），
  且资产 ID **硬编码 23 个**，加 bot 会让校验报错，塞进家庭域注册表还违反 `DOC-LAYERS.md` §4.4；
  ②「把 `control`/`billing`/`backup` 归口」错：校验器**强制**这三项保持 `UNKNOWN`；
  ③「补 NAS 实测值」错：注册表**禁止出现 IPv4**。
  **订正已写进方案 §5.1 留痕** —— 教训：方案文档本身也会说谎，写完「该怎么做」必须去读校验规则。
  实际改动：`y7000p` / `nas` 补实测规格与 `reachability`、`intel-mini-01..05` 断掉循环引用并说清未确认身份、
  `ROADMAP.md` 的 NAS 与 Bot 池两行改为引用注册表。校验 → `REGISTRY_OK: 23 assets`。
- **过程中抓到自身三处错误**：`expand()` 不查存在性（测试自己抓到的）、扫路径 token 用字符串拼接破坏反引号配对、
  **`~/.config/l4-kernel/` 被我标成「双机存在」而实际只在 MBP**（又一个跨机混淆，已改）。
- **W0 状态**：W0-1 ✅ / W0-2 ✅ / W0-6 ✅ 已完成；W0-3 / W0-4 / W0-8 未开始（零批准可自主推进，W0-3/W0-4 在
  local-ops 仓，W0-8 是每日闭环 fx / weather 两个失败任务）；**W0-5 阻塞**（需与另一条会话协调 `~/Workspace`
  的 43 条 dirty）；**W0-7 阻塞**（mini 内存止血 ＋ omlx 僵尸 pid，运行时变更**需用户当次授权**）。
- **本批次未做**：未开 bet、未写台账 done、未新增 ADR；未动 `~/Documents` 任何内容；未改 `~/Workspace` 的 43 条 dirty；
  未动 PVE 防火墙 / MBP NAT / WISP；未处置 14 TB 的 `Getea` NTFS；未卸载模型、未清 pid、未改网关或 key；
  未改 `control`/`billing`/`backup`（校验器强制 UNKNOWN）；未充值、未重跑 `install.sh`；未删备份、未轮换密钥；
  未动 local-ops 仓。

## 2026-10-22（21:55 CST · W0-6 落地：记忆层只读探针 + 台账采样主机订正）

- **W0-6 已完成**（全局方案 v2 的零批准项，只读 + 文档，零机器变更）：
  `scripts/memory_layer_probe.py`（只读探针，两个模式）＋ `tests/test_memory_layer_probe.py`
  （32 项合同测试，**已接 CI**）＋ `docs/MEMORY-INVENTORY.md` §9 订正 ＋ `docs/START_HERE.md` §15
  同步订正 ＋ `AGENTS.md` 登记命令 ＋ 方案文档新增 §5.0 执行进度。
- **读数①（台账跨机）—— 同一探针在两台机器上跑出决定性对照**：同一份台账，
  **MBP 命中率 94%（62/66 存在）**，**mini 只有 58%（38/66）**；声明体量 41.1 GiB，
  **mini 实测仅 5.3 GiB（12.8%）**，MBP 实测 69.4 GiB。
  ⇒ **采样机是 MBP，已是验证结论而非推断**。缺失全是大户：`funes` 8.8 GB、`kilo.db` 20 GB、
  `mimocode` 1.2 GB、`orca/ai-vault` 1.46 GB、`copilot/session-state` 5.1 GB、`zvec-grep` 8.1 GB。
  **根因是台账通篇写「本机」却从未标注采样主机** —— 该错误此前已传播到 `docs/START_HERE.md`，一并订正。
  另有 **4 条声明在两机都不吻合**（`zvec-grep`/`codebase-memory`/`zhixing-artifacts`/`tokensave`），
  已登记台账 §9.5，**不裁决**（口径不同 / 已清理 / 抄录错误三种可能）。
- **读数②（摄入边界）**：`KOS_L4_ROOT`（KOS 包默认值）与 cockpit `L4_DOCUMENTS_ROOT` **双双指向
  `~/Documents`**，12 个域全部落入覆盖范围：**单位域 `work-docs` 19.1 GiB / 19,679 文件**、
  **家庭域 `family` 8.3 GiB / 3,536 文件**（嵌套子域已去重，不重复计）；`KOS_HOME`
  `~/Workspace/data/kos` **不存在** ⇒ 索引侧是空的。**探针只做量化，未做任何修复** ——
  摄入边界的修复属 W1/W2，需第 6 条不变量先获用户点头。
- **过程中修掉自身 8 个缺陷**（体量配对错位 / 嵌套域重复计数把 19.1 GiB 算成 38.1 GiB /
  glob 展开导致命中率虚高 / `--no-sizes` 给出假体量判定 / 区间 `20–28 KB` 语义 /
  **自指污染：订正段与抬头里的整树根被当成台账声明路径** / **省略 `~/` 前缀的简写被链接成假路径** /
  同实体重复声明体量重复计入），**并改正了自己写错的一处数字**
  （agent-sessions「17 根 / 5.0 GB」→ 实测 **16 根 / 9.2 GB**）。
  教训：**探针读的是文档，文档里任何反引号路径都会被当真；转述的数字不进正式台账，除非本机复算过。**
- **W0 状态**：W0-6 ✅ 已完成；W0-1/2/3/4/8 零批准可自主推进，**待排期**；
  **W0-5 阻塞**（需与另一条会话协调 `~/Workspace` 的 43 条 dirty，等用户给窗口）；
  **W0-7 阻塞**（mini 内存止血 ＋ omlx 僵尸 pid，运行时变更**需用户当次授权**；实测空闲 135 MiB / swap 4.6 G）。
- **本批次未做**：未开 bet、未写台账 done、未新增 ADR；**未动 `~/Documents` 任何内容**（探针只读）；
  未改 `~/Workspace` 的 43 条 dirty；未动 PVE 防火墙 / MBP NAT / WISP；未处置 14 TB 的 `Getea` NTFS；
  未卸载模型、未清 pid、未改网关或 key；未充值、未重跑 `install.sh`；未删备份、未轮换密钥。

## 2026-10-22（21:15 CST · 全景迭代与优化方案 v2 落位：四份只读勘查 → 十症状）

- **方案已落位**：`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md`（v1 32,586 B → **v2 62,103 B**）。
  这是**提案**，不是施工：§2 四项拍板是问卷超时自动采纳的**工作假设**，§3.1 第 6 条不变量**待用户点头**，
  §6 的 5 个 bet **尚未开**，§5 的波次**尚未排期**。遵守蓝图 §10 防复发条款：
  **未写入任何台账 done、未派生 bet、未新增 ADR、未新增台账。**
- **诊断从 7 个症状扩到 10 个**（S1–S10），同一个病：*声明与执行之间的缝隙从未被当作验收对象*。
  v2 新增三条：S8 记忆台账跨机失真、S9 知识摄入层无 `data_class`、S10 算力侧「有模型 ≠ 模型在跑」。
- **两个降本结论（改变了 W1 的排序）**：
  ① **bot 池不用建** —— `lb-task/0.1` 扩展（含 `data_class` 硬拒）**已部署在 5 台 bot 上**（监听 `:8080`），
     VM101/102 也跑标准实现（`/health` 200），但 `/opt/lb-worker/` 只有 `app.py`、**零工单** ⇒ **缺的只是派工端**。
  ② **统一召回不用建网关** —— `MOS` 的 `routing.py` 已有 8 intent→backend 映射、RRF(k=60, limit=20)、
     2500 ms 预算，缺的是**接线与 `data_class`**。
  ⇒ W1 的执行面与记忆面从「建设」降级为「接线」；派工端必须落在 **MBP**（mini 直连 `192.168.77.0/24` 全失败）。
- **v2 最有价值的新证据**：`docs/MEMORY-INVENTORY.md` 的 14 套记忆层 / 38.1 GB / 9.6 GB **不在本机**，
  实测在 **MBP**（本机只有 7 套、`~/.local/state` 仅 272 K）—— 两份**独立**勘查交叉印证，台账未标注采样主机。
  另有 `KOS_L4_ROOT` 默认即 `~/Documents` ＋ `L4_DOCUMENTS_ROOT` 指向它 ⇒ **`@工作文档/卫健委` 16 GB
  单位资料正落在个人检索层覆盖范围内**，而记忆 RBAC 对 `data_class` 零命中。
- **算力实测**：mini 空闲内存 **135 MiB** / swap **4.6 G** / swapouts 795,869（撑爆它的是与 MBP 重复的两个 splash）；
  **aetherforge 双实例共用同一把 `AETHERFORGE_API_KEY` 且 `OMLX_MODE` 不同**（同一 model id 落到不同物理机）；
  magpie 三实例且 mini→Studio 嵌套两层；Studio oMLX 43 模型目录 **RSS 94 MB**；bot 池 20 核/80 GiB **load 0.00**。
- **本批次只做只读勘查与文档**：未开 bet、未写台账 done、未新增 ADR；未卸载模型、未清 pid、未改网关进程或 key
  （**W0-7 mini 内存止血待用户点头**，是唯一有即时崩风险的动作）；未动 `~/Workspace` 的 43 条 dirty 与
  omo 的 22 处 Phase 12 WIP；未动 PVE 防火墙 / MBP NAT / WISP；未处置 14 TB 盘的 `Getea` NTFS（会毁数据）；
  未充值、未重跑 `local-ops/install.sh`；未删备份、未轮换密钥（轮换须在厂商后台执行）。
- **待用户四件事**：① 确认或改口 A1–A4（尤其 A3 主环 / A4 每周 inbox）；② 点头 W0-7；
  ③ 给 W0-5（omostation Panorama 读数修复）一个协调窗口；④ 明天 WISP 先跑只读 `scripts/wisp-preflight.sh`，
  顺序不可颠倒：**WISP 切换 → 定稿 101.fw → 最后撤 MBP NAT**。

## 2026-10-22（20:31 CST · Tombstone Guard 合成验证实测 2/8）

- **合成检查器已建立**：`scripts/storage/tombstone_guard_synthetic_check.py` 只加载包内
  `memory_tombstone_guard.py`，在临时目录内执行 8 组隔离用例；不读取真实记忆、不接入原生存储。
- **实测结论：2 PASS / 6 FAIL**。通过项为快照幂等和查询不可见；失败项为 consent 硬阻断、
  lineage 级联清理、WAL 崩溃语义、部分失败回滚、多后端降级语义、WAL 丢失后重导入复活。
- **报告已本地固定**：`reports/local/v34-goal03/tombstone-guard-synthetic-20261022/report.json`
  （`reports/local/**` 保持不入 Git）。失败结论已同步
  [`docs/V34_TOMBSTONE_GUARD_SYNTHETIC_GAPS.md`](../docs/V34_TOMBSTONE_GUARD_SYNTHETIC_GAPS.md)。
- **边界不变**：这是候选材料缺口实证，不是生产恢复链验收；不能据此宣称防复活率 0。
  第二张 14TB 到货后仍按既定只读复验单执行，`Getea` NTFS 数据处置继续等用户拍板。

## 2026-10-22（20:20 CST · P1 批次：解释器版本守卫 + compliance 契约修复 + 分支收口）

- **PR #23 已合入 main（`5527a42`）**：MBP 的 `fix/memory-secret-scan-surfaces`（密钥扫描器四个静默零修复 + Ops Engine v0.3 温度监控与物理过温安全闸）经 [PR #23](https://github.com/starlink-awaken/work-agent/pull/23) squash 合入，两处台账冲突按时间轴拼接，CI 全绿；分支已删（留证 `1ef1d73`）。远端分支回到 `main` + `prep/omo-studio-20261019` 两个。
- **P1-3 解释器版本假红已修 —— 根因不在测试**：`ops/studio/benchmark-native-route.py` 用 `asyncio.timeout()`（3.11+），在 macOS 默认 `/usr/bin/python3`（3.9.6）下抛 `AttributeError` 并被兜底 `except Exception` 吞成 `STREAM_FAILED`，于是每个用例都假红。处置：模块加**早失败**版本闸（不再静默产出错误基准）、测试加 `skipUnless`（3.9 下干净跳过 15 项，3.13 下 10 项照常跑）、`ops/studio/` 4 文件 7 处 `dt.UTC` 归一化为 `dt.timezone.utc`、AGENTS.md 与 `ops/studio/README.md` 写明解释器要求。
- **Studio 侧核实无崩**：venv 实测 Python **3.12.15**，health/snapshot 的 plist 都指向该 venv → `dt.UTC` 在真机可用，**生产路径未受影响**；非交互 shell 的 `python3` 亦为 3.12.15，只有交互登录 shell 才落到 3.9.6。
- **compliance 此前一直在「对着 oMLX 断言」**：硬编码 `cwd` 绝对路径 + 端口 18080（mini 上是到 Studio oMLX 的 SSH 隧道）+ 启动错误丢进 `DEVNULL` → lb-worker bind 失败后测试对 oMLX 发请求，产出 6 个「404 != 400」假结论。处置：仓库根从 `__file__` 推导、端口取空闲回环端口、测试实例只绑 `127.0.0.1`（不把可执行作业的服务暴露到所有网卡）、启动失败或身份不符**显式跳过**而非冒充通过。修后 mini 上**真正跑起来 6/6 通过**。
- **密钥扫描面契约判据订正**：面清单是**跨机共享的并集**，mini 与 MBP 装的 agent 不同（mini 无 `.kimi-code`/`.prime`，`.reasonix` 只装 skills 无会话落盘）→ 原「每个根都必须存在」只在策展机成立。判据改为「该 agent 在本机**确有会话落盘**却缺清单根」才算清单过期；三种合成场景校验过仍有牙齿。
- **P1-6 已自然满足**：`~/.localbrain-bot-expected-offline` 今天已被清成只剩注释行（散热维护结束），过期的 bot-03 行不在了。
- **随身 WiFi 相关（P0-1/2/3）按用户指示推迟到明天**，本批次未触碰。
## 2026-10-22（20:03 CST · UM870 第一张 14TB 核验）

- **网络路径已验证**：Mac mini（`192.168.31.237`）→ Tailscale MBP（`100.68.80.44`）→ UM870（`192.168.77.10`）。Mac mini 不在实验网，UM870 不可达是网络边界问题；MBP 经 `en8` 可访问实验网。
- **第一张 14TB 已核验**：仅 `/dev/sda` 出现为 TOSHIBA MG08ACA14TE，SN `71E0A08JFRVH`，14.0TB，RTL9201 USB 桥接。SMART health PASSED；short offline 自检 `Completed without error`；20:03:29 CST 温度 37°C。
- **已有占用阻断初始化**：`/dev/sda2` 为 12.7T NTFS（label `Getea`，UUID `80602F19602F1606`）。在用户确认该 NTFS 数据处置前不初始化、不写盘、不建池。
- **第二张 14TB 未出现**：`/dev/sdb` 不存在，`lsusb` 也未见第二块盘；需现场检查供电/USB线/上电开关。不能声称两张已到货。
- **第一张盘只读抽样通过**：2026-10-22 20:17 CST 从首、中、尾各读 256 MiB，均退出 0；中段约 220 MB/s，尾段约 133 MB/s，前后温度均为 37°C。测速仅作连通性证据，不作为强制合格标准。
- **conveyance 自检不支持**：UM870 于 20:17:14 CST 返回“Conveyance Self-test functions not supported”。short offline 已通过，记录 UNSUPPORTED 即可，不代表失败。
- **后续按第二张明天可能到货推进**：到货后必须重新执行设备身份、SMART、自检和只读抽样；估计时间不作为到货证据。

## 2026-10-22（20:15 CST · 14TB 到货声明 + UM870 网络不可达）

- **PR #20 Parser 修复已合并**：merge commit `198815d`，CI 通过，远端分支已删除。本地 main 干净（仅未跟踪 `.serena/`）。
- **14TB 到货为用户陈述，未核验（已被 20:03 CST 复核取代）**：用户称两张 14TB 已到货并接入 UM870；与原记录的 28TB 规划一致（2×14T 镜像），
  但尚未实际读盘确认型号/容量/序列号，GOAL-03 P0 仍未启动。实际复核只发现第一张，且 second disk 仍缺。
- **UM870 当前不可达（本机验证）**：本机 MBP 在 `192.168.31.x`，UM870 在 `192.168.77.10`；
  ping 与 SSH 22 端口均超时，专用密钥 `~/.ssh/id_ed25519_um870` 本机不存在，Tailscale 节点中无 UM870。
  10-17 历史审计中 UM870 曾可直连（192.168.77.x 实验网），当前本机不在该网段，也无跳板路由。
- **新增只读探针**：`scripts/storage/um870-disk-preflight.sh`，支持 `--local`（UM870 现场执行）或
  远程可连时执行；只枚举磁盘身份与占用，不读块、不运行 SMART、不建池、不写任何配置。
- **下一步等待现场或网络通路**：需 UM870 侧直接执行探针，或用户提供可达路径（如跳板机/VPN）后再远程只读核验。

## 2026-10-22（19:40 CST · 双机仓库同步 + 分支合并 + 复盘）

- **mini 与 MBP 的 `work-agent` 已同步到同一 main（`ffe25cf`）**；MBP 本地 `main` 此前落后 8 个提交，现已快进对齐。复盘全文见 [`docs/2026-10-22-SYNC-RETROSPECTIVE.md`](../docs/2026-10-22-SYNC-RETROSPECTIVE.md)。
- **分支合并**：`origin/fix/egress-second-layer-uos-20261022`（`623d9e0`，origin/main 的后代）经 [PR #21](https://github.com/starlink-awaken/work-agent/pull/21) squash 合入 main（CI pass），+1492 行第二层出网阻断排查与随身 WiFi 切换实施包。
- **远端分支 7 → 2**：删除已被 main 覆盖的 `feat/v34-merge-20261022`（`4f98f6e`）、`feat/sync-local-main-20261022`（`5691125`）与已合入的 `fix/egress-second-layer-uos-20261022`（`623d9e0`）、本轮的 `chore/sync-egress-20261022`（`2fb8d74`）；**保留** `prep/omo-studio-20261019`（`a991efa`，治理台账要求：main 上游历史 SHA 可达性 + CI 覆盖 `prep/**`）。
- **MBP 上 932 行未提交工作已保住**：用户授权提交到 `fix/memory-secret-scan-surfaces` → `ffb77b2`（Ops Engine v0.3：温度监控接入引擎 + 物理过温安全闸 + 节点掉线告警），再合入 origin/main（`9b3addd`，3 处冲突按时间轴/并集解决），**两次 push CI 全绿**。该分支**尚未合入 main，待评审**。
- **并发会话事故已处置**：19:11–19:14 另一条会话在同一工作目录改代码，我的一次 checkout 把它的提交挤到了我的分支上（`fe623f6`）。已还原：提交归位到它的 `fix/scene-card-stream-parse`、主工作目录 HEAD 还给它、我方后续全程改用**独立 worktree**（`~/Project/work-agent-wt/sync-egress-20261022`）。**零工作丢失**，其提交后独立成 PR #20 合入 main（`198815d`）。教训：checkout 是全局副作用，实施一律独立 worktree。
- **发现（未修，已登记为 P1-3）**：`tests/test_studio_native_benchmark.py` 在系统 python3（3.9.6）下 3 failures + 3 errors，CI 的 Python 3.13 全绿；在 mini 的 main 同条件复现 → 确认为版本差异，**非合并引入的回归**。
- **本轮未做**：未执行任何部署/切换类脚本、未改任何运行态配置、未触碰权威 `~/Workspace`、未启动 Broker claim、未发通知、未改写 git 历史。MBP 那条分支只提交推送、**未合入 main**。
## 2026-10-22（15:30 CST · Ops Engine v0.3 温度监控接入）

- 用户授权接入：温度采集已进巡检周期、落 `thermal_history`、进快照与 SwiftBar 菜单栏（`🌡75.0°C`，≥80°C 换 🔥）。
  实测散热维护后全舰队最高温 75.0°C（bot-02），周期 3s→7.7s，服务已重启并由服务自身产出带温度快照。
- **过温/空闲休眠策略已实现但门闸关闭**：`on_critical=notify`（`sleep` 未启用）、`idle_sleep_enabled=false`。
  原因：bot 池当前无派工器，「无任务」恒成立 → 自动休眠等于整池睡死；且 WoL 魔术包唤醒未实测
  （网卡 `wakeup=enabled` 已核、ethtool 未装）。已交付 `bot_sleep.sh` / `bot_wake.sh` 手工能力，
  「睡一台、醒一台」验证通过后才允许切 `sleep`。未挂起任何节点。
- 验证：39/39 引擎合同测试、6/6 合规测试、`project_check` 全绿；版本 0.2.0→0.3.0，README 补温度章节。
- 追加「物理绝对上限」硬件安全闸：bot/vm 93°C、host 98°C 触发 → 本机弹通知 + 逐步关机
  （bot→vm→宿主；宿主先关 VM 卸载负载再复测）。三重防误杀（异常读数判传感器故障、关机前复测、dry_run）。
  **当前 `dry_run=true`，不会真关机**；转实战需改 `thermal.absolute.dry_run=false`。单测 12/12。
  明细见 `tasks/PROGRESS.md` 同时间条目。
- P0/P1 收尾：bot-05 掉线 9h 定性为二层无响应（用户手动重启恢复，根因待定）；用户决定暂不配 Bark（接受在场保护）。
  新增掉线翻转告警（`node_offline`/`node_recovered`，真机验证）与日志时间戳；全量 169/169。P2（引擎迁离 MBP、校准 93°C）待用户决策。
- P2 落定：引擎留 MBP（AC `sleep` 已为 0；合盖仍睡眠，彻底禁睡需用户 `sudo pmset -c disablesleep 1`，未代跑）；
  不迁 PVE（会失去 osascript 唯一通知通道且需私钥落 PVE）。阈值维持经验值 93/98。

## 2026-10-22（后续 · GOAL-04 Parser PR #16 已合并）

- GOAL-04 共享 Parser 已按用户授权完成收尾：`feat/goal04-scene-card-document` 以 squash 合入 main（merge commit `b22baa6`），CI 通过，远端分支已删除。本地 main 已 fast-forward 到 `b22baa6`。
- 变更范围仍为 4 文件：`lib/__init__.py`、`lib/scene_card_document.py`、`lib/scene_card_tools.py`、`tests/test_scene_card_document.py`。定向 15 测试与此前全量非 compliance 套件结论已在合并前分支完成；本轮合并后未新增重复全量跑。
- 新增 `docs/V34_GOAL04_INTEGRATION_READINESS.md`，固化三入口接线前置、实施顺序、验收与停止线；CI 补充 PyYAML 依赖和 15 项 Parser 定向合同。这是实施准备，不改变权威 Workspace 阻塞，也不是 accepted Specification。
- **权威 Workspace 仍阻塞**：HEAD `4602ddb9…`、43 条 dirty、无 accepted Parser Spec 路径，与上一条只读复核一致。三入口接线仍等待 owner 收尾与 integration root 同步授权。
- GOAL-04 后续未实施项仍包括 `workflow_dispatch_helpers.py` 的 `ControlCapsuleSigner`（FIX-01 / Issue #4225）与 `workflow_mesh.py` 的既有 Lease 扩展（FIX-04 / WP-102），两者目标源码均在权威 Workspace 内，须等同一集成窗口。

## 2026-10-22（08:40 CST · 记忆体系密钥暴露面：复核 + 修四个静默零 + 台账订正）

- **复核结论（已校正）**：mcode 自身活体面已清零（`v2/sessions` Tier1=0/Tier2=0；`v2/sqlite` Tier1=0），
  但**活体的 agent 会话与配置面此前从未被真正扫过** —— 修好聚合面 bug 后实测：
  `agent-sessions` **Tier1 995 处**（241,570 文件 / 38.1GB）、`agent-configs` 差集 **Tier1 65 处**（含活体配置）、
  `local-state` 备份与隔离区 **Tier1 873 处**（9.64GB）→ **全机 Tier1 约 1,933 处**。
- **四个静默零**（工具报「干净」但实际没扫 / 闸门没在判定）：① 文本模式扫二进制（上一会话已修）
  ② 面路径指向单文件被 `os.walk` 跳过 ③ **逗号聚合面被 `os.path.exists(整串)` 整个跳过**（最严重：
  `agent-sessions`/`agent-configs` 一次都没跑过）④ **登记表解析依赖 PyYAML**（只在 user site-packages，
  CI 上失败 → Tier1 闸门结构上永不可能阻断还打印「✅ 零命中」）。四个全部已修。
- **补面**：新增 `mavis-runtime-db`（快面）与 `local-state`（非快面，9.64GB）；面清单移除已不存在的 `~/.droid` 根。
- **测试 11 → 19 例**，并改用自带检测器 mock（上一会话加进 CI 的那步本来必红 —— CI 机器没有 `~/local-ops/bin/secret-scan`）。
- **未做**：未删备份、未脱敏活体、未轮换密钥、未 push、未开 PR —— 处置方式待用户拍板，
  密钥轮换需在厂商后台操作，push/PR 按 `docs/GITHUB-MAINTENANCE.md` 须用户当次授权。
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
