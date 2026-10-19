# mini 与 Studio 的存储落位建议

原库保持原样；1TB盘上的mini保留副本已完成散列核验，尚未切换应用路径、卸载、拔盘、格式化或删除数据。盘号为2026-10-19现场快照，重新插拔后可能变化，操作时以卷UUID和实际设备重新核对。

## 现有三块物理盘

| 物理盘 | 卷与已用 | 实际用途/依赖 | 建议落位 |
|---|---|---|---|
| 2 TB，当前 disk6 | `Lex`，318 GiB已用 | `cold-backup`，冷备资料 | 留在mini，保持独立于Studio的副本 |
| 1 TB，当前 disk8 | `Model`，214 GiB已用，718 GiB可用 | INDEX明确为试错盘；`omlx`运行目录约19 GiB，另有历史镜像回退目录 | 先留mini；运行时与历史回退核对后，再决定保留为mini试验盘或改作Studio工作盘 |
| 4 TB，当前 disk10 | `MOVESPEED` 115 GiB；`SHAREDMODEL` 848 GiB；`SHAREDWORK`近空 | 主模型库、多个应用资源及冷模型共用一块设备；LM Studio当前打开该卷 | 最终优先规划给Studio，但先完成应用/路径切换再物理迁移 |

`MOVESPEED`位于该4TB盘的一个2TB APFS容器；`SHAREDWORK`和`SHAREDMODEL`位于另一个2TB容器，共享空间与配额。不能把各卷的可用容量简单相加，也不能把同盘不同卷算成独立备份。

主库细分：`lmstudio`约778 GiB、`ollama-models`约40 GiB、`Unsloth`约19 GiB、Docker资源约3.8 GiB、VoiceStudio约3.5 GiB。Model盘的INDEX提示MOVESPEED冷仓中有唯一副本，未经第二副本验证不得清理。

## 推荐顺序

1. **已完成**：Studio内置盘先复制了常用27B 4bit模型（15个文件，约16.08 GB），源/目标逐文件SHA全部一致；推理、中文、JSON、流式、双并发及错误模型拒绝等7项基础检查通过。源库保持原状。
2. **下一步**：盘点LM Studio、oMLX、Ollama、Docker等对4TB卷的引用，把重推理消费者落到Studio。mini只保留实际需要的小模型/应急缓存和控制状态。
3. **切换窗口**：保存配置与当前任务，停止相关消费者，确认无打开文件，再由用户安全推出并将整块4TB盘接到Studio。不能仅搬其中一个分区。
4. **重接后**：先核对所有卷UUID、权限和原文件；保持原卷名与目录结构，逐应用重新登记资源根，做真实加载/生成和重启验证。mini如需访问库，优先按需复制或只读共享；活跃Ledger/数据库保持主机本地单写。
5. **稳定后**：再评估1TB盘。其历史回退目录保留到独立副本和恢复演练通过；任何清理另行确认。Lex继续做第二主机冷备，另规划NAS/P10独立副本。

## 迁移验收与回退

- 迁移前后每个应用有源路径、目标路径、配置摘要、停止/启动回执及真实功能检查。
- 文件复制以源/目标SHA匹配验收；软链、索引与权限单独验证，目录存在不能代替可用。
- 物理移动前取得当前窗口确认；现有打开文件必须退出，不强制卸载。
- 回退为停止Studio相关消费者，把原盘安全接回mini并恢复原配置；没有源文件删除和磁盘重分区。
- `work-agent`仓库、安装pin与运行状态保持分离；模型库不承载唯一控制账本或唯一恢复材料。

对应总计划：B0资产核验、B3推理落位、B5备份与恢复。当前建议不是已经执行的物理搬迁。

## 扩展坞随盘迁移的补充

用户确认4TB为扩展坞与盘组合，物理切换须整体考虑。2026-10-19读取USB拓扑：DK5A1-4T在USB控制器0的USB3 Hub下；同一控制器的USB2 Hub下还有Gaming KB、2.4G Wireless Receiver及MCP01。仅凭拓扑不能确定全部外设的机壳连接，操作前按实际线缆复核；mini需要保留的键鼠/接收器先换到机身或保留的Hub。

mini当前默认路由使用内置Ethernet `en0`，与USB扩展坞独立；1TB My Passport位于另一个USB控制器3，2TB Lex位于控制器1。当前这两块盘不随4TB组合直接迁移，但仍应现场确认是否共用电源。不能拔掉mini内置网线：Studio持久代理仍借用mini。

可切换信号必须同时满足：

- mini默认网络与SSH保持可达，键鼠留置完成；
- 对4TB三个卷的应用、后台服务、缓存/软链引用完成登记，mini仍需的资源已有本机副本；
- 关闭卷上消费者，系统正常推出整盘成功，没有强制卸载；
- Studio已预留接口和电源，重接后按卷UUID验收，再改应用资源根。

现在已具备独立Studio模型副本和远程连接；mini的LM Studio仍打开原库，尚未进入可直接拔线状态。本轮未停止这些用户应用，也未发出实际拔线指令。

已定位的静态引用：mini的LM Studio `downloadsFolder`指向`/Volumes/SHAREDMODEL/lmstudio`；`~/.ollama/models`是指向`/Volumes/SHAREDMODEL/ollama-models`的软链。切换前必须为mini的Ollama明确保留本地模型或停止该消费者，不能让软链无声悬空。LM Studio内部索引也含旧路径，不能只改一个设置字段就宣布迁移完成。

## 生成实例归属复核与保留副本

此前将`lms ps`的generating状态归因于mini本机，进一步通过`lms link status`复核后予以纠正：实例的deviceIdentifier `120b7395cfa289d56d2cce7084c17b35`属于MacBookPro M5。mini的本地LM Studio进程打开模型目录用于索引；不能以本地存在同名文件推断推理发生在mini。

因此，保留副本准备可继续，不停止MBP上的远端生成。mini的`/Volumes/Model/mini-retained-20261019/`将接收完整Ollama库和当前同名GGUF模型目录（含视觉投影与tokenizer，18,490,357,065字节）。复制使用追加方式，不删除源文件；散列验收后才进入应用路径切换。目录创建或复制进程启动不代表迁移验收通过。

三个卷的稳定标识（重接时核对，不按旧disk号操作）：

| 卷 | Volume UUID |
|---|---|
| SHAREDMODEL | `7B762734-0E1B-4E2B-92EA-D32641384578` |
| SHAREDWORK | `ABEDBB21-FAA6-46A0-BC83-1722B3CB7A3B` |
| MOVESPEED | `8715B96B-AB60-43B9-958B-BB1FC4986EFE` |

SHAREDMODEL与留下的Model卷当前Owners均Disabled。mini UID502、Studio UID501；接到Studio后仍须核查实际访问权限，不能直接对整库做递归chown。

## 保留副本实测回执（20:44后）

- Ollama：1,217个普通文件，43,233,279,828字节，源/目标逐文件SHA全部匹配。
- GGUF模型：3个文件（主模型、视觉投影、tokenizer），18,490,357,065字节，源/目标SHA全部匹配。
- 新Ollama副本内4个历史导入软链改为指向新副本的相对路径；两个原有qwen3.5别名断链仍为旧问题，未补造缺失权重，不影响现有4个Ollama注册模型的复制证明。
- 用户确认会把mini的键鼠接收器留下；内置网口保持连接。
- 正常退出Ollama返回“用户已取消”，随后读取IOConsoleLocked确认mini处于锁屏；GUI无可访问窗口。没有强制终止或绕过锁屏，应用配置与原软链未切换，三个原卷仍挂载。已请求用户解锁后继续。
- 仍需：正常退出消费者→备份并切换mini资源路径→验证Ollama目录/实际模型读取与LM Studio索引/服务→正常推出整盘→通知用户搬线→在Studio核对卷UUID并配置资源根。
