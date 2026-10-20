# reports 全量覆盖与冲突审计

审计日期：2026-10-19。性质：只读资料审议与后续工作建议；没有访问目标设备、运行包内脚本、测试、生产服务或账户。唯一新增文件为本报告。

第1–7节保留本次历史审计的统计、来源摘要与建议；后续交付位置见[第8节](#8-后续处置索引2026-10-20)，不把当时建议误作当前待重建项。

## 1. 范围与证据口径

本报告以 `/Users/xiamingxing/Project/work-agent/reports/` 的真实文件为源；复核当前隔离 worktree 的 `materials/README.md`、`docs/2026-10-19-GAP-ANALYSIS.md`、`.omo/plans/2026-10-19-landing-plan.md`、`.omo/task-pool.json`。下列 V321、V33 均指真实本地解包目录：

- V321：`/Users/xiamingxing/Project/work-agent/materials/extracted/v3.2.1/OMOStation-v3.2.1-HumanValue-20261018/`。
- V33：`/Users/xiamingxing/Project/work-agent/materials/extracted/v3.3/OMOStation-v3.3-Panorama-20261018/`。

`VERIFIED_FILE` 仅表示本次读取、哈希或结构检查成立；`RECORDED_OBSERVATION` 表示本地既有回执所记观测，本次未重新连接实机验证；`UNKNOWN` 表示没有足够证据；建议均为 `PROPOSED`。

应用 pdf/docx 技能：DOCX 只读读取 `word/document.xml`，404段、无 tracked insertion/deletion；两PDF沿用已有 `materials/derived/*.txt` 语义副本并用原件SHA证明同一输入，未重新逐页提取/版式审校。当前Python无pypdf，系统无pdftotext；未安装依赖。不能声称本轮验证了PDF逐页排版或所有图表。五份织星本轮不是新版本。

## 2. 全量清单与重复关系

本次清单生成时共有 **42个普通文件**：6份外来原件、1份UM870盘点、35份本地证据。类型：3 ZIP、2 PDF、1 DOCX、1 MD、31 JSON、2 LOG、2 TXT。reports正在由并行主任务维护，清单是本次读取时快照。五份织星原件SHA与 `materials/source-manifest.json` 同名条目逐一完全相同；`_副本` 不代表新版本。不应重复导入153机会、61任务或既有WP编号。

`home-agent-plan-v3.zip` 为新增资料线，2026-10-13设计版；21成员、20个MANIFEST摘要全部匹配，manifest自身未列入自校验。不执行其脚本/AGENTS/交接指令。home-agent细审由独立审议任务负责，本报告只承担索引与重复核对。

| 相对 reports 路径 | 字节 | SHA-256 |
|---|---:|---|
| `UM870_AUDIT.md` | 5745 | `18c6e3b6de8e903d2324c393e3a6475b284302d125d821c05ffba74393491d26` |
| `home-agent-plan-v3.zip` | 38592 | `cd95d84c65e3cee24488da76cd0ee29a3cb7d728b43d91cbef52eb992ffd0844` |
| `local/2026-10-19/final-audit.json` | 1046 | `9902dcc5689f8ed556b7db466bb53b8e0967afdd4c23b09269c6267257a0a748` |
| `local/2026-10-19/final-backup-restore.json` | 478 | `6db85ab22bcd6fdca4dd1ba3fb6435bf4700bb5ebf14c2caec83717f00264773` |
| `local/2026-10-19/github-phases.json` | 668 | `b71b2fcbb5ee9384eafccbf1950518c47e3660d70fdde275bb3f9a7326ce55c0` |
| `local/2026-10-19/migration-final.json` | 391 | `84ffaf19dac4d72fa55f6d68e694faa7a7bc002859028032ffadc7ecbefa7207` |
| `local/2026-10-19/migration-project-files.json` | 6067 | `39f7c77734d5115630a3b24e241f9fc31cd97a41ac345092db846ee3b4403b2c` |
| `local/2026-10-19/mini-retained-35b-verify.json` | 10448 | `62f37b07caf30fd20417458f2f4ad6b19a29a7eeb7579ab7a26258783ca1ea3e` |
| `local/2026-10-19/mini-retained-gguf-verify.json` | 1122 | `340482423e7b0a47bb7051f8aab6354e5ca62f5f2026448fc4848e7a5e8718cf` |
| `local/2026-10-19/mini-retained-ollama-verify.json` | 285636 | `e280f444979eb5fad10273ae3f869158231b182516cd00125afefff826238c27` |
| `local/2026-10-19/model-transition.json` | 629 | `dfd74f2531bf52bf58bf8aa6deee408acae039df26408c4c45e919cf237600a9` |
| `local/2026-10-19/negative-probes.json` | 149 | `606b9d9ce1021034adfa291d24c1a2d6512dccd8d7d7654ab2e78e25bfb8ee97` |
| `local/2026-10-19/ollama-catalog-before.json` | 584 | `feb8d703ed8e126d1ef0eb10f1f2c70b7ee38bd4c547ca322f628fd3817cf2b5` |
| `local/2026-10-19/ollama-source-links.json` | 869 | `c5ea443dbec638f396818f1db5981823ec1adc5749f4f9b6a94d9ab93c0f4e95` |
| `local/2026-10-19/package-audit.json` | 1814 | `ac8012ce8a10a9c9b3d6cb0accb942f9d56dd497f125ec85dc27131b8b1b6fa9` |
| `local/2026-10-19/storage-cutover-preflight.json` | 554 | `b4c1279a1c06d715bc5b3ac98d8ff3f5cebe7b85002483131b1379eb18e521d9` |
| `local/2026-10-19/storage-cutover-state.json` | 633 | `5a6c918567925a7dd70a8825d85c870cc058d4ddadde0588aa7ff9a41fabfaf2` |
| `local/2026-10-19/storage-eject.json` | 478 | `ff501a266551e4cf34b605570a81d0f7eacb5c8fe880fe2514da34b27239f056` |
| `local/2026-10-19/storage-path-switch.json` | 421 | `1d558f7220f48a42bf43a114f495818f8f6bf97fc8da931178c326532746f889` |
| `local/2026-10-19/storage-retained-plan.json` | 611 | `813d4c8769b155828c3e791248d7c942e334d3583f7a383a1ed03d468a2cb258` |
| `local/2026-10-19/storage-services-before-eject.json` | 773 | `5e110798bd575e7f61bc2e337b2de806454a6087dd3583b003ea303c4a1220d1` |
| `local/2026-10-19/storage-symlinks.json` | 1690 | `c60c932d633109126b444bcef50fb31eda661dbdd4474f957eb1484a2a47cd99` |
| `local/2026-10-19/studio-backup-final.json` | 474 | `22156926d57c33ef91959ef541170dce4d6e4f837b0d0b8fcb228a55e52b5fb5` |
| `local/2026-10-19/studio-config-backup.json` | 448 | `00241e0bd0891492d6627bee648dd7ffe76671e43427009f9611346615b0c6f5` |
| `local/2026-10-19/studio-lmstudio-gguf-final.json` | 466 | `5f25811f4edc573b97136cc3a715aafb543b3eaccbcc3f25d4c1f840b572784e` |
| `local/2026-10-19/studio-lmstudio-gguf-generate.log` | 539 | `5210d115089037949ccb6e5cd31f9706f80621f98e54f908597c78edc07c55f1` |
| `local/2026-10-19/studio-lmstudio-gguf-load.log` | 18603 | `a150ebd533dfd7713b927643974031727291f725e044967b1e03ce7c0b8ee5de` |
| `local/2026-10-19/studio-lmstudio-index.txt` | 24184 | `06924970a420f079502e80ac97c365f7e5c305443e667e308c351e3004fa507f` |
| `local/2026-10-19/studio-model-copy.json` | 207 | `a806889099645f1af25c643b0be86a42d09b94a05575b7d15afc2803f5d037a3` |
| `local/2026-10-19/studio-physical-final.json` | 2700 | `4d1aa13acf75d8807fd68df44acb91dbfcad1e72269cd06a9f64fe5e88a62ee6` |
| `local/2026-10-19/studio-physical-pinned-final.json` | 2700 | `021d8f9fe904d96f2b568209bcfe58d7265ae13deea74869f4b0f25e1ed819fc` |
| `local/2026-10-19/studio-post-move-external-9b.json` | 4236 | `9444a198fba9e5372491627b39c8871b8176fff27843eb433f917620968ff62f` |
| `local/2026-10-19/studio-post-move-internal-27b.json` | 4246 | `e531bc69d4bd56e9116dbe5492931705f5d4ae4fbc056f7c5a22e7fa21ac8255` |
| `local/2026-10-19/studio-runtime-final.json` | 2826 | `a3eac83a3d9c08d39edb81285a93a1ae6d166a5caf52d787f861cde8f40b6580` |
| `local/2026-10-19/studio-storage-final.json` | 567 | `88635738dc9a0fcf965f74011b9e0e270eb7ad2f372eb6d99e4f661f54fa9fe3` |
| `local/2026-10-19/v33-package-verification.txt` | 978 | `b15ee9c5ba52fcc99b9f9b50aa607b2bcffde749c877df2959fef02fbe8fad0a` |
| `local/2026-10-19/workstation-audit.json` | 3244 | `aca619fe1d4ebfacb8399b3df3ee73afe93e1b649a5aad5bc753cce101396d42` |
| `织星OMOStation_v3.2.1_人本价值与场景实证强化全量包_副本.zip` | 7648916 | `2c4c801808dcd0571f91e020c69563f0169d333ddfd1842787972198c1db91e5` |
| `织星OMOStation_v3.3_全景数字大脑与多Agent一键协同全量包.zip` | 322649 | `b848e0c70e34abb915ab240db0852fc2aaba1320b125afac7f4c07711c672836` |
| `织星v3.2.1_人本价值反向审议专册.docx` | 56912 | `bccd113ddb8a0c635d675b09a44af4916b220b7b9720497d5812a79c19f51812` |
| `织星v3.2.1_人本价值反向审议专册.pdf` | 820563 | `eaf83033463ce9b27b79d7967773717a03a363c2d2d5badb6517fa4b14cceaa7` |
| `织星v3.2.1_全量整合阅读总册.pdf` | 2973571 | `20b7529398a47500ca6875537d953cb00abc0f4b5567547072d40c04753739a7` |

## 3. 已覆盖的主题与保留边界

| 来源章节 | 既有覆盖 | 审计结论 |
|---|---|---|
| V33 `18-ONE-COMMAND-ORCHESTRATOR/`、`19-CANONICAL-FIXES/` | GAP-01..08、B1 | 已识别假PASS、dry-run污染、许可与Broker/记忆持久性问题。保持阻断；本次未重新复现，不新写“已修复”。 |
| V321 `16-HUMAN-VALUE-REVIEW/` F01..F10 | GAP-09/14、B0/B2/B4/B5/B6 | 主线已有需求、注意力、供应链、共同错误、TCO、主体性与退出；缺口集中在依赖顺序和可复验验收。 |
| V321 `07-DELIVERY/`、`14-SCENARIO-DELIVERY/` | 61候选编号与SCAT/HEAT引用 | 编号保留并不等于合同全部验收；静态映射与真实oracle仍需分开。 |
| V33 `16-HUMAN-VALUE-REVIEW/01-HUMAN-VALUE-AND-30-HEAT-人本价值审议与30项HEAT测试.md` | GAP-09；materials权威声明 | 30 HEAT与60%自动退役保持研究提议；不得以任务pool引用HEAT就升级为原生硬门。 |
| `UM870_AUDIT.md` §一与§六 | GAP-10、B0.3 | 10月16日无VM与10月17日两VM是时间演进；不能删旧记录，也不能把首段“等待安装”当当前行动。实际现状仍需新观测。 |

## 4. 需要补入计划的具体差异

| ID / 优先级 | 来源与具体问题 | 现有覆盖与缺口 | 可直接执行的下一步及验收 |
|---|---|---|---|
| RA-01 / P0 条件准入 | V321 `16-HUMAN-VALUE-REVIEW/00-反向审议总论与优先级.md` 将F04供应链、F05撤回列P0；`04-记忆出处撤回与数据生命周期.md`、`05-MCP供应链与权限变化.md` 给负例。 | B2在第4–6周真实执行；FIX-04在B4、FIX-06在B5。任务依赖不保证首条slice使用的工具已锁定、写入记忆可撤回。 | 为每个slice增加 `uses_tools/uses_persistent_memory/data_domains`。使用工具时先固定来源+摘要+权限并过对应扩权负例；写记忆时先过持久撤回/恢复负例。暂不使用能力则明确禁止调用并验证零写。最小安全子集前置，完整扩展仍可B4/B5。 |
| RA-02 / P1 指标合同 | V321 `13-VISION-SCENARIOS/覆盖度指标合同.yaml`、`02-场景覆盖度与Cockpit仪表板合同.md` §0–3：COV-D/V/O/S/R/H/U 七类。 | SC-WP-008已在B5，不能称完全遗漏；B2字段仅scene/run/verdict/时间账，未明确cohort/window、正式journey、去重与unknown分母负例。 | 在B2先落离线只读指标合同，B5再做UI。验收分母0→NOT_DEFINED、权威不可读→UNPROVABLE、同run多投影不重复、拒绝/未回复不计accepted、AUTO/INFRA不进业务分子、过期投影不报有效。标题“六张/六维”改“七类”，不更换ID。 |
| RA-03 / P1 资产计数 | `.omo/task-pool.json` HW-P0标题“六台…UM870+5×Intel mini+Studio”；home原包六台不含Studio。 | B0会逐机核验但标题已混合两个scope，实际加总7台。 | 明确新购范围与盘点范围：home六台；本轮新增Studio时七台。以asset_id清单算数量，保留物理ID与角色别名，不按IP认设备。无对应实机证据继续UNKNOWN。 |
| RA-04 / P1 数据分类 | V33 `05-GOVERNANCE/01-PEP-DATA-SOVEREIGNTY-六级敏感度与记忆防复活.md` 六级；SC-WP-006标题五类；home设计三类public/personal/restricted。 | GAP-15已要求domain+主体+目的；没有跨来源分类映射的明确产物和冲突验收。 | 建映射矩阵，保留data_domain与sensitivity分别建模；不能将personal/restricted一对一吞并六级。测试单位内部/家庭/未成年人/健康等重叠标签、主体撤回、未知类默认拒绝；映射未经原生项目核准不改变PEP。 |
| RA-05 / P1 合同可追溯 | V321 31 WP/77原验收、14 SC-WP/43 SCAT/6 SCR；新30 HEAT为候选。 | 当前pool只列tests字符串且evidence_ref为空；没有每个引用的来源章节、oracle命令、当前实现、授权、阻断场景表。 | 生成可审查acceptance registry：原ID、来源文件+章节、契约摘要、implementation_ref、oracle/负例、NOT_RUN原因、native_gate映射。无法解析的GATE/HW引用标UNRESOLVED，先查V33对应合同，不能自行造测试。验收每个planned任务tests引用都可追源，研究HEAT不能自动晋升Gate。 |
| RA-06 / P1 价值时间表 | V321 `16-HUMAN-VALUE-REVIEW/10-实施序列与权威工作包对照.md` 提出四周节奏；`14-SCENARIO-DELIVERY/01-场景推进工作流.md` §6要求双周复盘。 | 12周计划B2首运行第4–6周、B6第10–12周，并提双周无采纳停扩建；没有明确从何时开始计窗，可能空等至B6才决策。 | 定义两套时钟：工程里程碑与真实业务观察窗；首条真实run起计14/28日。第14日就记负样本、净注意力和是否冻结扩容，第28日人工复审，不必等B6。无真实run时为NOT_STARTED，不伪造0采纳率。 |
| RA-07 / P1 主体性与阶段变化 | V321 `16-HUMAN-VALUE-REVIEW/08-人生阶段家庭主体与数字连续性.md`、`09-自主边界不自动化和退场机制.md`。 | B0明确10+3、B6人工决定；仍需条件变化后的主动暂停和原生状态分离验收。 | 给候选决策保留actor、source、as_of、expires/review_condition、MANUAL_PREFERRED等标签；合成演练家人撤回/岗位变更后停止调用，历史冻结不被新标签解冻，手工优选不计失败。只读提议不能自行更改Scene lifecycle。 |
| RA-08 / P1 本地回执语义 | 35本地证据的文件名多含final/verify/pass。 | 既有gap将Studio初始缺口与后续回执分散记录；没有统一scope、时序、supersedes、freshness。 | 归并证据索引，记录observed_at、host、scope、source_sha、check、claim、不证明什么、supersedes。缺时间标UNKNOWN；存量观测标HISTORICAL，不以文件名final推定当前。详见下节。 |

RA-01为条件门：公开研究并明确不写持久记忆时，无需等待整个记忆平台完成；但必须证明没有调用该能力。上述是候选计划修正，不能据本报告自行投递正式生产任务。

## 5. 回执可证明与不可证明的范围

| 证据路径（相对reports） | 已读取事实 | 不得推导 |
|---|---|---|
| `local/2026-10-19/studio-physical-final.json`、`studio-physical-pinned-final.json` | 均pass；scope明确 synthetic physical backend only; no gateway or business acceptance；12:22与12:44 UTC两次观测。 | AetherForge已接入、真实用户采纳、全模型质量或长期稳定。 |
| `local/2026-10-19/studio-lmstudio-gguf-final.json` | load/generate为true，strict_digit_only_pass为false，scope仅smoke。 | 指令遵循或strict oracle已通过；必须保留负结果。 |
| `local/2026-10-19/studio-backup-final.json`、`final-backup-restore.json` | 配置白名单、第二物理主机、隔离目录恢复；archive_count从3到5；cleanup仍DISABLED。 | 任务DB一致性、VM完整恢复、全机恢复、RPO15min/RTO4h或可删除旧配置。 |
| `local/2026-10-19/studio-runtime-final.json` | source_head为be0d7c…，physical_pass=true。 | 该SHA自动等于其他final报告的SHA。 |
| `local/2026-10-19/final-audit.json` | head为6fe495…，clean=true、proxy_http=200、runtime_code_matches_head=true；无顶层observed_at。 | 两个SHA矛盾已消除、此文件最新、HTTP200证明业务。先查host/范围/时间及运行路径，不能把两个不同对象强行合并。 |
| `local/2026-10-19/storage-cutover-state.json` | observed_at与superseded_by均有值，source_deleted=false。 | 原始数据已删除；只凭旧phase就认为最终挂载与路径状态。 |
| `UM870_AUDIT.md` §四–六 | 初轮计划后追加两VM、安装介质、VM恢复演练记录；出口/NTP当时待核。 | 旧“无VM”仍当前，或已记录演练等于现网网络隔离/当前安全。 |

其余较大模型校验JSON仅读取文件元数据、顶层字段和哈希，未把文件数组、凭据或原始日志全文复制进本报告。日志/索引不因被ignored就有发布许可。没有扫描/输出密钥值；没有对全部日志做秘密不存在的断言。

## 6. 建议进入下一轮的审查包

1. 资料维护者产出统一source registry与accepted/superseded冲突记录；五份同SHA仅绑定原索引，新home原包另成资料线。
2. 计划维护者以RA-01/02/03/04/06修正现有61项任务的描述、条件依赖与验收，保持原ID，不派生第二任务队列。
3. 独立审查者只读核对acceptance registry与原文，抽查所有P0门、指标unknown/负样本、scope及counterexample；可重复读取原件重建结论，不能只复述本报告。
4. 实施者先进入相应原生仓，补齐运行权威/正式claim与明确scope，再以worktree完成一条低风险slice；后续测试与生产授权由主流程处理。
5. 每轮证据登记input SHA、改动、check/exit、native run、日期、unknown和下一步；每14日人工价值复盘。若未来需要常驻/定时agent，单独登记实际调度、暂停与失败回执，文档机制不等于已运行自治循环。

## 7. 尚未验证与检查说明

- 本轮完成本次42文件清单/大小/SHA；五原件与既有manifest逐项比对；home ZIP manifest 20/20匹配；DOCX XML结构只读解析；既有计划与关键合同人工交叉检查。
- 未运行任何包内脚本、单测、构建或设备操作；遵守分派任务的禁止tests要求。本报告没有“代码修复完成”的声明。
- 未重新验证此前430项内部哈希，不将此前记录改写成本轮结果；未逐页视觉审校PDF/DOCX，未逐条执行77/43/6/30验收。
- 当前运行权威、最新模型质量、全量备份恢复、实际家人同意、单位网络许可仍须按目标仓与当前授权现场核实。

## 8. 后续处置索引（2026-10-20）

原42文件快照、审计日期、来源摘要和RA建议保留。本节只指向后续交付，不能证明对应真实执行已经完成：

- 验收ID、来源及绑定见[验收注册](ACCEPTANCE_REGISTRY.md)。注册与合同不将UNRESOLVED或NOT_RUN升级为已执行。
- 条件依赖、准入门与价值事件见[Slice准入](SLICE_ADMISSION.md)。已有合同与真实slice、运行oracle、人工价值采纳分别验收。
- 当前实施顺序与阶段接续见[持续计划](ITERATION_PLAN.md)。资料元数据登记和语义消费的区别见[证据去向导航](OPS_REPORTING.md#证据去向导航)；不要为补历史建议重建第二队列或重复已交付注册。

## 9. 六个发布门引用的定点追溯（2026-10-20）

本轮定点核对11份已登记原件与六个ID的24处既有提及。`GATE-A`至`GATE-E`及`GATE-FINAL`仍为UNRESOLVED/NOT_RUN；当前注册表的NO_DEFINITION表示未找到符合已审来源策略的精确ID定义。v3.2.1的`07-DELIVERY/验收发布与失败回退总门.md:3–33`已有Gate A–E的证据、安全、技术链、用户成果和运维约束，但未给这些精确ID或跨版本绑定。Gate与DG只有阶段组合关系，不能自动别名。

两项工作包需先对账合同：

| 工作包 | v3.2.1 `07-DELIVERY/workpacks.yaml` | v3.3 `17-PANORAMA-TASK-MAP/master-task-map.json` | 接续条件 |
|---|---|---|---|
| WP-603 | 2013–2077：只读独立总审议；check_ids为R05/R06 | 1815–1842：owner、依赖及tests改为GATE-A..E | 原生owner明确审议范围、检查组合与来源绑定；不直接重命名原验收ID |
| WP-604 | 2078–2141：L0决策支持，check_ids为R07/R08；2134明确只形成决策候选、不写正式批准回执 | 1869–1888：L3基线签署、Root Pin与归档，tests为GATE-FINAL；仍HOLD_FOR_APPROVAL | 先明确准备材料与Principal实际签署的职责、批准身份/scope/时限和旧版有效性，再决定合同变更 |

由既有OMO owner/Principal治理流程审议这份跨版本差异，补齐精确发布门定义与证据要求后，再审议来源策略是否扩展。这里没有新建原生Task/Claim、签署回执或修改Root Pin，61项候选及注册策略保持原样；原生owner具体身份和正式批准仍待核。

完整局部追溯与原件SHA/行号在ignored的`.superpowers/sdd/acceptance-gate-trace-20261020/REPORT.md`及`INDEX.json`；报告原字节SHA为`76c044986e87f06b4ef04f5a945ca4d06b2b651c0d826417213130032aab8885`。本节仅登记资料语义和授权边界差异，没有运行Gate、安全或故障验收。
