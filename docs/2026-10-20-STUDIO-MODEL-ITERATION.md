# 2026-10-20 Studio 模型与恢复迭代

观测时间：2026-10-20 11:32–11:40 UTC。目标为 Mac17,14 / M5 Max / 64GB。评测只使用公开合成短提示，串行请求；不构成质量排名、容量基准或生产准入。

## 现况与验证

- oMLX LaunchAgent 保持运行，loopback `127.0.0.1:18080`；并发上限 2、内存保护 48GB；模型根目录仍为内置目录与 `/Volumes/SHAREDMODEL/lmstudio`。没有重启服务、改路由或增加应用。
- 串行调用 `Qwen3.6-27B-MLX-4bit` 返回 `OK`，HTTP 200，端到端约 7.23 秒、输出 1 token。该模型在调用前已载入；单次短请求不能代表吞吐或冷启动。
- `Qwen3-0.6B-4bit` 在 `enable_thinking=false` 的算术短提示上返回正确结果 `4`，HTTP 200，约 1.21 秒、输出 18 tokens。此前两次更短预算请求发生续写/截断，未计为质量通过。
- 外盘 `openbmb/MiniCPM5-1B-MLX` 返回 HTTP 409。原权重文件为 52,838,175 字节，oMLX 报告 safetensors 数据偏移超出文件长度；模型目录总计约 60MB，不能作为健康模型使用。
- 官方 [openbmb/MiniCPM5-1B-MLX 固定 revision](https://huggingface.co/openbmb/MiniCPM5-1B-MLX/tree/9879b18bf2928355fcdf4287635388a3665a40cb) 显示权重 608,026,621 字节。已将该 revision 下载到独立候选目录 `/Volumes/SHAREDMODEL/lmstudio/openbmb/MiniCPM5-1B-MLX-verified-9879b18`；权重 SHA-256 为 `a23e0c5c79944a0b2cc92cb9ab79376b4dce41e2312383727e21ee43fe19cb4f`，与官方响应的对象摘要一致。原目录未覆盖。
- 候选目录当前未出现在 oMLX `/v1/models`，因此还没有候选权重的本机推理验收。oMLX 管理 API 要求管理员认证；本轮不绕过认证，也未触发会卸载当前已载入模型的全量重扫。
- FileVault 为 On。异机备份回执为 2026-10-19T14:32:10Z，记录 7 个归档、31 个配置文件通过隔离目录恢复；范围仅限 allowlisted 配置，不是模型权重、整机或异地灾备。当前不需要额外安装备份工具。

## 复核更新（2026-10-20 20:02 Asia/Shanghai）

用户已授权修复、继续调研/测评并推进 OMLXC 与 AetherForge 接入。以下为后续只读复核：

- Mac Studio 硬件确认：Mac17,14、M5 Max、64GB；oMLX LaunchAgent `com.local.work-agent.studio-omlx` 运行，监听 `127.0.0.1:18080`，最大并发 2、48GB 内存保护。故当前服务只接受本机连接，不能被 MBP 直接访问；接入必须选用已治理的安全通道，不应改成 `0.0.0.0` 暴露。
- 外盘 `/Volumes/SHAREDMODEL` 约有 1.0TiB 可用空间，磁盘不是新增 16GB 级候选模型的首要限制；但候选模型下载尚未启动。MBP 对 Studio 的 tailnet `:18080` 请求超时，与 loopback 监听现状一致；尚未确认尾网服务桥接方案。
- 修复已完成：旧 MiniCPM 目录保留在 `/Volumes/SHAREDMODEL/.work-agent/model-quarantine/20261020T114955Z/MiniCPM5-1B-MLX`；官方 revision `9879b18bf2928355fcdf4287635388a3665a40cb` 的权重现位于原规范目录，大小 608,026,621 bytes，SHA-256 `a23e0c5c79944a0b2cc92cb9ab79376b4dce41e2312383727e21ee43fe19cb4f`。`/v1/models` 返回 HTTP 200 且包含 `MiniCPM5-1B-MLX`。先前通过本机 API 的短功能请求确认算术、中文输出及 JSON 约束可用；这些仅是物理后端冒烟，不代表 OMLXC/AetherForge 或生产验收。
- Studio `/v1/models` 当前列出 41 个 ID，并包含 MiniCPM；`/v1/models/status` 返回 `model_count=42`。两处计数差异尚未解释，须在集成前核清模型类型/重复 placement 的统计语义。
- MBP `omlxc status --json` 为 ready、未 degraded，但登记节点只有 MBP、Mac mini、Y7000P，**没有 Mac Studio**。`omlxc models list --json` 所有列出的 placement 均未显示 Studio。因此本机模型虽健康，仍未进入 OMLXC 可调度目录。
- `cockpit` 裸全局入口因缺少 `rich` 无法导入；在 `~/Workspace/projects/cockpit` 中执行 `uv run cockpit --help` 可正常启动。MBP 上 `cockpit bos resolve bos://compute/aetherforge/infer --json` 可解析到 AetherForge 推理端点。实测 `cockpit ask` 当前因本地 AetherForge facade 返回 HTTP 401 而未能进行推理；这也是所有后续路由评测前需修复/验证的阻断项。未读取或输出凭据。
- `ops/studio/verify-node.py` 源码的 argparse `--model` 参数会传给 catalog 检查及各项请求；之前关于它忽略参数的怀疑不成立。历史那次 Qwen 回执只能证明当时实际执行的默认模型检查，不能归到 MiniCPM。往后验收须在回执中核对明确模型 ID，且通过 AetherForge→OMLXC 的批准链路执行，不能用脚本绕开产品路由。
- Workspace 主树当前有其它活跃任务和全局 workflow locks；AetherForge 工作树有用户已有的未提交隐私路由代码/测试。禁止复用或关闭这些锁，禁止覆盖已有差异。代码集成需等治理流程允许后，在目标项目隔离 worktree 里完成并分别验收。

## 模型筛选结论（调研候选，不代表已下载或验收）

Mac Studio M5 Max 64GB 的现有 oMLX 内存保护为 48GB。按模型权重估计值还必须为 KV cache、图像 token、服务、并发和 macOS 留出空间，不能将名义上下文上限直接当作可承载上下文。

| 优先级 | 候选 | 适合场景 | 主要约束与判断 | 来源 |
|---|---|---|---|---|
| P1 | Qwen3.8-27B MLX 4-bit（约 16GB 权重） | 代码、工具/Agent、多模态图像视频、长文档 | 官方模型卡报告 262K 原生上下文、视频/视觉与推理控制；4-bit 社区转换由 mlx-vlm 构建。先固定不可变 revision，实际上下文先从 16K/32K 开始测。作为当前 Qwen3.6 27B 的第一优先对照候选。 | [Qwen 官方卡](https://huggingface.co/Qwen/Qwen3.8-27B)、[MLX 4-bit 发行](https://huggingface.co/mlx-community/Qwen3.8-27B-4bit) |
| P2 | Gemma 4 26B-A4B MLX 4-bit（约 15–16GB） | 多模态、图像/视频理解、通用助手 | MoE 适合本机内存；官方卡包括图像、视频以及 E2B/E4B/12B 的音频说明，26B-A4B 不应假定支持音频。采用 Gemma 条款而非 Apache；部署前核对商用/再分发义务、prompt 模板与近期 MLX 兼容性。 | [Google 官方卡](https://huggingface.co/google/gemma-4-26B-A4B-it)、[MLX 社区转换](https://huggingface.co/mlx-community/gemma-4-26b-a4b-it-4bit) |
| P3 | Qwen3.6-27B MLX 4-bit（现有） | 基准与回归对照 | 已在 Studio/工作资料中；必须记录真实 revision 与 chat template，作为同硬件、同请求、同 context 的基线，而不能只比较不同来源的排行榜。 | 当前 Studio catalog；[Qwen3.6](https://huggingface.co/Qwen/Qwen3.6-27B) |
| P4（实验） | Qwopus3.6-27B-Coder MLX 4/6-bit | 仓库代码、结构化工具调用 | 社区微调且模型卡明确称实验性；宣称的 SWE-bench 数值使用 RTX 5090/GGUF/不同 harness，不可外推到 M5 Max 或 oMLX。只有在通用代码任务与 tool-call 格式测试过关后再考虑。 | [作者模型卡](https://huggingface.co/Jackrong/Qwopus3.6-27B-Coder)、[MLX 社区候选](https://huggingface.co/mlx-community/Qwopus3.6-27B-Coder-6bit) |
| 暂缓 | Qwen3-Coder-Next 4/5-bit | 长上下文代码 Agent | 当前库存估算权重约 43.85/53.59GiB；4-bit 已接近 48GB 服务保护线，尚未计 KV 与系统开销，5-bit 超线。Studio 不应先安装/常驻；如果要测，需单独维护窗口、短 context、单模型、资源 guard 和可恢复方案。 | Studio 当前模型库存清单与 oMLX 保护值 |
| 暂缓 | Nemotron-Cascade-2-30B-A3B | 高阶 reasoning/Agent coding | NVIDIA 官方卡支持超长上下文，但该模型发布说明聚焦 vLLM/特定 reasoning/tool parser。当前没有足够证据证明社区 MLX 转换在 oMLX 的格式、模板与工具链上成熟；先不作为首轮安装对象。 | [NVIDIA 官方卡](https://huggingface.co/nvidia/Nemotron-Cascade-2-30B-A3B) |

模型许可证以模型源仓库当前许可证文件和具体 revision 为准；表内规格是筛选信息，不等于复现实测。Qwen3.8 官方卡列出的 benchmark 也不能当作本机结果。

## 评测设计与接入顺序

1. **接入准备**：恢复 AetherForge facade 可认证的只读健康与调用路径；通过合规 workflow 在 OMLXC 中注册 Studio 节点、oMLX backend、已修复 MiniCPM 及候选模型的物理 placement；用配置 validate/diff 审核变更。Studio 只监听 loopback，网络桥接必须复用允许的 Tailscale/SSH/受控代理契约。AetherForge 只新增业务别名映射，不复制后端、模型驻留或容量策略。
2. **模型可用性 gate**：先走 BOS → AetherForge → OMLXC 做合成短文本单请求；确认响应模型 ID、路由计划、节点/backend、日志 request ID 与服务端使用模型一致。shadow 模式仅校验 route plan，不视为 Studio 推理通过；生产默认保持不变，active 要等逐项验收后再提议。
3. **质量集**：固定公开合成任务，覆盖中英文指令遵循与拒答、JSON schema、代码补丁/单元测试、工具调用参数/多轮、摘要长输入、图像 OCR/图表、视频帧（如启用）。每任务至少 3 个 deterministic seeds 或规范的逐题评分；人工盲评与自动校验分开，所有数据不含私密仓库/用户资料。
4. **性能与资源**：每模型单独冷启动与热请求；短/中/目标 context 三档，单并发后再并发 2；记录 TTFT、prompt/generation tok/s、端到端 P50/P95、输出 tokens、加载时间、峰值内存/Swap、错误率/超时。一次只保留一个 27B 级候选在载，利用 48GB guard；越界立即停止并验证服务恢复。
5. **发布准入**：候选对照 Qwen3.6 baseline；质量达到任务门槛、格式/tool contract、延迟、峰值内存与许可核查均通过后，才进入 AetherForge staging alias，再通过 shadow 观察、灰度 active、回滚演练。所有生产切换仍以单独验收为依据。

当前没有执行上述完整 benchmark；MiniCPM 仅完成物理后端短冒烟，AetherForge `cockpit ask` 401 与 Studio 未登记两个阻断仍存在。

## 当前执行状态

MiniCPM 损坏权重的修复、保留旧目录、固定 revision 下载及本机短功能检查已经完成。新增 27B 候选尚未下载；Studio 节点尚未登记到 OMLXC；AetherForge 入口目前 401，因此未开始候选模型的完整评测，也未切换任何生产路由。代码集成要遵循 Workspace 的全局工作流锁和目标仓隔离 worktree 要求；已有用户差异保持不动。当前先以 Qwen3.8 4-bit 为第一候选、Qwen3.6 4-bit 为基线，Gemma 4 26B-A4B 4-bit 为第二候选。
