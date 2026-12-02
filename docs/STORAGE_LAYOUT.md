# mini 与 Studio 的存储落位

## 当前状态：已完成物理切换与功能检查

2026-10-19：4TB盘与扩展坞已从mini正常推出，用户整套接到Studio；三个卷的UUID匹配，Studio已实测工作卷写入、fsync和读回。没有强制卸载、重分区、删除原模型或递归chown。

| 物理盘 | 当前/最后已知主机 | 角色与现状 |
|---|---|---|
| 4TB DK5A1扩展坞组合 | **Studio** | `SHAREDMODEL`主模型库，`MOVESPEED`冷模型，`SHAREDWORK`工作卷；保留原卷名与目录结构 |
| 1TB机械盘（旧记为 My Passport / `Model`；实物身份待按序列号/UUID复核） | **i9** | 用户于2026-11-09报告已转挂i9；只读核验记录`/dev/sda1`（ext4，label `scratch-1t`）挂载于`/mnt/scratch`；与旧`Model`盘身份未核，实际用途、保留策略和故障恢复未验收 |
| 2TB Lex | **mini** | 独立冷备资料；本轮未清理或改备份策略 |

2026-10-19迁移现场记录：mini使用机身Ethernet `en0`，Studio通过受限SSH隧道借用mini代理；用户确认把mini键鼠接收器留下。该次读数显示1TB、2TB盘当时仍挂载于mini。用户2026-11-09更新称1TB机械盘现已挂到i9（实物身份仍待按表格核对）；该次历史读数不代表当前盘位，2TB Lex当前位置也未重新核验。扩展坞的键鼠、其他接口与盘属于整套物理操作，后续再搬时同样先核对线缆。

## 卷标识和容量解释

| 卷 | Volume UUID |
|---|---|
| SHAREDMODEL | `7B762734-0E1B-4E2B-92EA-D32641384578` |
| SHAREDWORK | `ABEDBB21-FAA6-46A0-BC83-1722B3CB7A3B` |
| MOVESPEED | `8715B96B-AB60-43B9-958B-BB1FC4986EFE` |

盘号随插拔变化，不能复用mini上的旧disk号。MOVESPEED在该4TB盘的一个2TB APFS容器；SHAREDWORK和SHAREDMODEL在另一个2TB容器。共享可用空间不能简单相加，同盘不同卷不算独立备份。

初始只读盘点（复制前）：Lex已用318 GiB；Model已用214 GiB、可用718 GiB；MOVESPEED已用115 GiB；SHAREDMODEL已用848 GiB，SHAREDWORK近空。主库中LM Studio约778 GiB、Ollama约40 GiB、Unsloth约19 GiB，另有Docker/VoiceStudio/Pinokio资源。这些是迁移前读数，不能当作当前剩余容量。

MOVESPEED索引指出其中有唯一冷模型副本；本轮只移动原物理盘，没有清理它，也没有把同盘卷算作备份。后续独立副本与恢复仍按B5推进。

## mini 保留库

位置：`/Volumes/Model/mini-retained-20261019/`。

| 子目录 | 文件与字节 | 验收 |
|---|---|---|
| `ollama-models` | 1,217文件，43,233,279,828字节 | 源/目标逐文件SHA一致；原四个模型的名称与digest未变 |
| `lmstudio/Solstice-AI/Qwopus3.8-27B-Flash-GGUF-1M` | 3文件，18,490,357,065字节 | 主模型、视觉投影、tokenizer逐项SHA一致 |
| `lmstudio/incoai/Qwen3.6-35B-A3B-Splash` | 57文件，20,949,478,660字节 | 补齐实际观察到的本地模型，逐项SHA一致 |
| **合计** | **1,277文件，82,673,115,553字节** | 原文件保留，没有镜像删除 |

mini的LM Studio `downloadsFolder`已切到保留库的`lmstudio`；`~/.ollama/models`已改指向保留库的`ollama-models`。原值及原软链保存在mini的`Library/Application Support/WorkAgent/backups/storage-switch-<时间>/`。其他模型随主库落到Studio，mini保留库没有冒充原778 GiB全量镜像。

新Ollama副本内4个历史导入软链已改为相对路径；两个原有qwen3.5别名仍缺少原始blob，未补造权重。这是既有遗留项，未把它们记为本轮新损坏或已修复。

**脱离原盘后的实测**：mini的Ollama目录digest保持一致，bge-m3实际生成1024维有限向量；LM Studio仍能列出保留模型；Model/Lex保持挂载，默认路由和Studio代理正常。mini的LM Studio本轮没有追加大模型质量基准。

## Studio 模型入口

- **LM Studio**：必须安装在`/Applications/LM Studio.app`。现已验证代码签名、完成初始化，`lms`加入用户PATH，外盘目录为`/Volumes/SHAREDMODEL/lmstudio`，索引到52个本地条目。原用户Applications副本移到私有staging备份，避免误启动。
- **oMLX 0.6.4**：原生CLI仍只监听`127.0.0.1:18080`；先扫描内置盘`.local/share/work-agent/models`，再扫描外盘LM Studio库。同名模型以内置副本优先，默认27B保持不变。当前发现41个条目，不代表所有模型均已通过功能/容量验收。
- **已验收样本**：内置27B与外盘`Ornith-1.0-9B-4bit`分别通过7项合成检查：目录、算术、中文、JSON、错误模型拒绝、SSE和双并发。
- **LM Studio运行时**：已选中GGUF Metal 2.60.0与适配M5的MLX NAX 1.13.1。外盘GGUF 9B实际加载、生成完成，测试实例已卸载。它仍输出推理段，不能把该样本记为“严格只输出数字”通过。
- **格式边界**：LM Studio中的Yuzu等格式不自动等于oMLX兼容模型；未为了凑齐目录列表复制、改名或冒充兼容。

Studio UID501、mini UID502；卷Owners原为Disabled。已核对读写权限，并在SHAREDWORK追加独立校验回执，实际写入/同步/读回成功。没有对整库递归改属主。活跃Ledger与数据库保持主机本地单写，SHAREDWORK上的回执不是权威任务状态。

## 回退与再次搬盘

1. 先确认实际卷UUID、当前消费者及运行任务，停止相关消费者，再正常推出整块物理盘；不强制卸载。
2. 要退回mini时，先停止Studio相关消费者并安全接回；按备份恢复mini的两个路径字段及原软链，保留新副本，不删源库。
3. Studio内置27B是独立副本；外盘缺失时优先使用该已验证基线。若主动重配外盘参数，目录必须实际存在，否则安装助手拒绝写入；重新接盘后按原生入口重扫或受控重启。
4. 固定代码pin、私有运行状态、模型权重和备份分开管理。依赖安装/编译与受控性能评测分窗口执行。

原始回执在`reports/local/2026-10-19/`及Studio的`Library/Application Support/WorkAgent/`，不上传GitHub。后续真实质量、能耗、TCO与生产网关准入按总计划B3/B5推进。

## mini Docker搬盘依赖恢复

旧DataFolder仍指已搬走的SharedModel卷，现已迁到`/Volumes/Model/docker-desktop-mini-20261019`。128GiB完整逻辑内容SHA一致，目标实占约4GiB；Docker daemon与11镜像、1卷、0容器已读回。原Studio数据保留，不视为同步备份。详见[恢复记录](MINI_DOCKER_RECOVERY.md)。mini Docker保留原5核/6GiB上限；与24GiB主机上的大模型并发必须先做容量安排，不默认同时常驻。
