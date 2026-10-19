# 原生fleet收敛补丁与迁移方案

状态：**可审查草案，未应用、未切换**。2026-10-19现场核对mini/MBP的指定fleet文件、脚本入口、相关cron与分组字段；未运行watch/metrics、通知、控制API或端口探测，未修改dotfiles、cron、网络、凭据和服务。既有事实报告不重写。

## 1. 明确下一步的实施基线

目标仓为 **MBP的`~/dotfiles`**，基线HEAD `f1e22939987ce92de585748f8b0349e1497fb455`。MBP唯一tracked dirty文件不属于本轮五个fleet目标文件；这些目标与该HEAD一致。后续须从此基线新建隔离worktree再实施，不在共享树修改，也不把mini的整个dirty树同步过去。

mini HEAD `124b84a483d34da1cf84dfa4c9a393a247bca3fa`，2803行tracked dirty。其中fleet.yaml与watch显示`MM`，consumer显示索引删除，虽然相关文件在磁盘可读。这包含index/worktree不同状态，不能据最终文件hash相同就重置索引、checkout或批量覆盖。mini当前安装watch还指向iCloud副本，不能直接当目标源码。

**治理核对范围**：两端分别检查`~/dotfiles/{AGENTS.md,CLAUDE.md}`、`sharedconf/{AGENTS.md,CLAUDE.md}`、`sharedconf/ClashConfig/{AGENTS.md,CLAUDE.md}`及其`scripts/`、`swiftbar/`同名文件，共每端10处，均未找到。不宣称整机无治理；当前用户提供的通用AGENTS约定仍适用。未搜索个人身份/MEMORY或Clash订阅文件。

| 固定位置 | MBP本轮权威 / 约束 |
|---|---|
| source | `~/dotfiles/sharedconf/ClashConfig/`（属于dotfiles Git根） |
| config入口 | `~/.config/clash/repo` → 上述目录；`fleet.yaml`含私有端点，不能复制到work-agent Git |
| install入口 | `~/.local/bin/fleet-watch.sh` / `fleet-metrics.sh` → source同名脚本 |
| 周期执行 | MBP用户crontab：watch每小时41分、metrics每小时33分；保留现状，不另装新fleet日采集 |
| legacy state | `~/.local/log/fleet-states`与`fleet-metrics`；后续只允许既有writer写，不由work-agent覆盖 |
| consumer | `sharedconf/ClashConfig/swiftbar/proxy-fleet.30s.sh`；本轮不执行 |
| 新资源观测 | work-agent的23项索引与私有回执；暂维持手动，周期整合待原生权威对账 |

## 2. 逐节点映射，不按总数盲合并

| 原生id → alias | mini / MBP | 现有策略 | 本批具体决策 |
|---|---|---|---|
| tencent-sh、tencent-sv、bj-aly、bd-bj、bwg2、bwg3、hk-vm → 同名alias | 两端均有，共7项 | 常规探测 | 保留identity与现有角色，不调整服务/端点 |
| aly → aly | 两端均有 | maintenance=true；原生OS仍为泛linux | 保留维护标记；SSH系统盘点成功不代表可以解除代理维护。维护结束须独立业务验收 |
| gcp → gcp | 仅mini有；MBP缺 | mini常规；本轮系统SSH超时 | 在资源索引保留；MBP原生先补inventory-only政策支持，再添加禁自动探测条目，不能直接插入导致扩权 |
| mac-mini → mini | 两端均有 | 常规；work-agent的asset_id是mini | join显式使用`mac-mini ↔ mini`，禁止改名让旧缓存失联；补本机/远程alias来源对账 |
| mbp → mbp | 两端均有 | 常规 | 保留 |
| y7000p → y7000p | 两端均有 | watch探SSH；metrics跳Windows | 旧运维范围不等于新collector自动授权；本轮不增加采集动作 |
| embp2014 → embp2014 | 两端均有 | optional=true | 保留休眠/不告警语义，保持办公优先 |
| studio → studio | 两端均缺 | 原生无行；work-agent已登记 | 准备inventory-only条目；先标明家庭物理推理/shadow、无公网代理服务，不自动添加proxy node_prefix |

原生mini13项=9云+4家庭；MBP12项=8云+4家庭。Studio两端都缺。原生`role/region`是展示与字符串分组依据，不是权限依据；`fleet-cmd -g`把`id+region+role`拼接做子串匹配，当前没有结构化groups，provider不参与此过滤。consumer的代理家族还会按代理节点名称子串分组；这与机器资产分组是不同维度，不能拿名称匹配替代节点授权。

## 3. maintenance / optional贯穿writer与consumer的合同

| 层 | maintenance=true | optional=true | 收敛要求 |
|---|---|---|---|
| fleet-watch writer | 不连接，强制写`id|down`，日志maintenance，不通知 | 仍SSH，quiet抑制变化通知 | 首批保留两列格式；被动汇总必须以政策优先解释，不能显示为真实故障 |
| fleet-metrics writer | 旧版只看fleet-states的down再跳过；缓存缺/陈旧可能仍连接 | 仍可采集（非Windows） | 草稿直接从YAML判maintenance并写`id|down|-|-|-`，不依赖watch新鲜度 |
| fleet-cmd | 当前忽略维护/optional | 当前忽略optional | 不能作为只读collector入口；后批默认只列计划，执行需显式动作/目标；改前清点调用者 |
| consumer汇总 | 从机器分母排除；node_prefix匹配的代理节点也排除故障率 | 从机器分母排除 | 维持现有计算，新增被动资源汇总单独显示策略状态 |
| consumer明细 | 优先显示维护，不取up/down为业务结论 | 非up显示休眠；up可正常显示 | 不把维护、休眠、缺采样、超时合并为离线 |

legacy格式精确为：`fleet-states: id|up/down`；`fleet-metrics: id|ok|cpu|mem|disk`或`id|down/unreach|-|-|-`。CPU值是load/逻辑核比例，可能超过100；不能叫精确CPU利用率。缺字段/非数值必须为UNKNOWN，不能按0渲染健康。被动读取还必须附文件mtime/age与source SHA，不把陈旧缓存算当前在线。

## 4. 已准备的具体代码草稿

仅在ignored私有目录`reports/local/fleet-native-draft/`，没有把endpoint配置、旧consumer全文或密钥原行写入草稿。目录700，文件600。

### 4.1 watch/metrics安全补丁

`fleet-native-hardening.patch`、两份候选脚本与`manifest.json`已生成；只涉及两个脚本，不修改fleet.yaml/cron/consumer。

- watch改为StrictHostKeyChecking=yes，禁止密码提示/本地命令/端口转发/自动更新主机密钥；固定`/tmp/_fw_calls.sh`改独占临时文件加EXIT清理。
- metrics改相同SSH约束；固定`fleet-metrics.tmp`改独占临时文件；直接尊重maintenance写legacy五列占位，不误触维护节点。
- 两脚本保留legacy状态格式、告警位置与调度，不扩目标名单。Strict=yes会将未知主机密钥阻断暴露出来，这是预期安全行为，不能回退accept-new来凑成功率。

匹配条件：watch基线SHA256 `5b88378c3a087f28f7850a97e37c366d135d321befbc39c7c763663384deb4ea`，metrics `2a376f2c20632fd2a7a113bec9777f2ada21d9de03616071fbc96454f96c9bc7`。两端dotfiles源码脚本目前匹配这两个hash，但**不能**套到mini当前iCloud安装watch。

已对草稿执行`bash -n`，未执行脚本或网络检查。本补丁仍保留旧watch的通知和端口探测，也尚未补全总命令超时/错误分类/排他运行锁；因此不能宣称已满足新collector只读合同或可直接启用新周期任务。

### 4.2 consumer凭据修复：受限转换器，无秘密diff

指定consumer中确有硬编码控制API凭据回退，同时把解析出的凭据传进Python argv；用户已被提醒轮换，报告不重复原值。草稿`rewrite-proxy-consumer.py`：

1. 只接受consumer整体SHA256 `ad991709170f6861d77b8fc8340cf93183c69c700e82a9aac216ced91fdae395`；不匹配直接停止。
2. 在内存删除shell凭据读取与硬编码回退，不生成包含removed/context秘密原行的unified diff。
3. Python argv只传配置路径，在进程内按原Bearer格式读既有配置；缺凭据时控制API返回None并明确显示未配置，不使用任何默认凭据。
4. 不读取配置文件实际内容、不调用控制API。默认仅内存转换、Python AST和bash语法检查，输出hash；仅显式`--write-candidate`才在转换器所在私有草稿目录追加候选文件，拒绝覆盖。

本轮只运行默认检查，未生成consumer完整候选。结果candidate SHA256为`b0988448e4ba7d64a7fc5935769a5ed1b6376fc7d3811ee998b24f5f675d7ad1`，AST及bash语法均通过。它是修复代码草稿，**没有轮换现有凭据**；原消费者退出地理后台刷新行为也未改，不能把脚本整体称为无网络。

轮换依赖边界：此consumer是已证实的调用方；控制API服务配置、其他客户端与有效凭据存储尚未在本任务范围盘点，不能声称依赖齐全。后续root先用不输出值的引用/调用方盘点确定原控制服务与消费者，再准备双端更新顺序、短暂失配窗口、有限只读验证及配置备份。回滚回退代码时不得恢复硬编码凭据；保留缓存展示并按受控配置恢复合法凭据。未完成依赖对账前不改服务认证。

### 4.3 被动状态适配器

`read-native-fleet-cache.py`是提供给root的只读片段，在MBP已有Python+PyYAML下读取已知fleet.yaml/两份缓存及git HEAD，只输出白名单alias、策略/原始/有效状态、数值、mtime/age、source SHA与fleet文件摘要，不含端点、账户、凭据或日志。不SSH、不写缓存、不新增周期采集；本轮未执行该片段，root可在自己的验证回执中运行。

## 5. 分阶段落地，禁止顺序颠倒

**N0，冻结实施输入**：MBP新建dotfiles隔离worktree，记录上述HEAD、五文件hash、原cron相关条目与已安装symlink路径；备份限私有目录。若基线/目标hash变化，停止重新对账，不强套patch。mini共享tree不参与自动合并。

**N1，先离线验合同**：仅在隔离worktree应用两脚本补丁；补默认不连接的policy/plan输出、15秒总超时与错误分类、排他锁，再考虑执行。consumer用hash转换器处理并做无凭据/有合成凭据的离线解析验收，不能拿真实控制API作普通测试fixture。

**N2，再解决名单与授权**：新增明确`inventory_only`/allowed_actions门禁，watch、metrics、cmd三者都先实现禁止未授权项连接，然后才加入gcp/Studio元数据行。保留gcpUNKNOWN、alymaintenance、Studio shadow。旧工具忽略新字段，故不能先部署新YAML再补脚本。端点仍留原生私有配置，不上传work-agent。

**N3，接被动展示**：work-agent只消费MBP旧缓存与已有Studio私有健康回执，显式join `mac-mini→mini`、标source和age；不写旧缓存，不新增dispatcher/Writer/另一份周期探测。接线后对比旧consumer分母与维护/休眠分类，解决“所有机器叫云机”的展示口径。

N3原生三读者的[实施合同](FLEET_CACHE_READER_PLAN.md)已按固定源码核对：dashboard、inventory和SwiftBar的完整入口都有独立在线动作，必须在加载配置与在线动作前分流纯缓存renderer。合同已按实际writer sidecar字段、摘要配对、独立TTL和缺数非0固定；[N3完整安全候选](../ops/native-fleet/n3/README.md)已实施并通过合成验收及独立复审，尚未部署。

**N4，最后按明确目标切换**：先部署已审阅pin和reader兼容，再更新writer/配置，最后切换cron固定路径。每次只动MBP一个调度点；保留旧脚本/cron快照与legacy缓存。mini旧iCloud安装入口另列后续迁移，不偷偷一起改。

当前已完成N0事实输入、N1历史候选与N2动作门禁离线实施/独立复审；N3统一读者接线已离线验收及复审通过，N4-A/B及C1固定启动器已完成非活跃安装和独立读回，真实周期链尚未切换。完整运行验收需要后续明确的目标动作；不能把语法通过或可应用diff当作部署完成。

## 6. 可自动检查的验收合同

| 合同 | 离线判据 / 后续有限现场判据 |
|---|---|
| 基线保护 | HEAD+两个脚本完整hash匹配manifest；不读取或打印endpoint字段；缺任何输入立即退出且不改live |
| 身份兼容 | id唯一；alias唯一；mac-mini映射固定；现有12项完整保留；gcp/Studio加入前所有执行入口已有inventory-only门禁 |
| 策略优先 | fixture中maintenance即使cache=up/缺失也不得连接；optional离线不计硬故障；UNKNOWN不是0 |
| 连接约束 | fake ssh记录次数：每目标≤1、无重试、总≤15秒、Strict=yes、BatchMode、零密码、无新增端口探测/通知模式；未授权目标计数0 |
| 格式兼容 | states仍两列；metrics仍五列；新策略分类用旁路安全字段，不破坏现有consumer；不存在截半/并发覆盖 |
| 错误可见 | timeout/auth/hostkey/unknown分别保留，非零退出不得整体伪绿；日志不包含原始stderr、IP或凭据 |
| 临时与锁 | 每次唯一temp；中断时清理temp但保留旧有效缓存；同时两进程只允许一个writer成功 |
| 凭据处理 | hash转换器只接受一已知源码；候选无回退literal、无secret argv；缺配置仍能展示缓存且不请求控制API |
| 实际切换 | 现场记录固定执行路径、source pin、一次真实回执与消费者结果；未改变的业务服务不重启 |
| 可回滚 | 私有备份hash可还原单脚本/cron条目；禁止全仓reset；维护/凭据修复不靠恢复明文回退值回滚 |

本轮仅检查草稿语法、受限转换器的内存转换及文件权限/ignored状态；未增加或运行测试文件、未运行原生采集、未调用控制API、未commit/push。后续实施者应将上述合同落实为各目标仓的适量离线检查，再按授权运行有限现场验收。

接续：N4统一绑定、完整代码包及MBP非活跃准备已有实际回执，详见[固定版本计划](NATIVE_FLEET_RELEASE_PLAN.md)。本页早期草稿和原live事实保持历史范围，不代表新候选已经替换旧脚本。
