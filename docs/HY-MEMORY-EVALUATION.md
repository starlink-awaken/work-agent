# hy-memory（Hy Memory 2.0）接入评估

**调研日期：** 2026-10-21 ｜ **性质：** 只读调研，**未安装、未接入、未改动任何既有记忆层**
**结论一句话：** **可以接，但不整体接、也不接成新的记忆权威**——按你既有的判断框架，它属于「机制」不属于「域」；值得接的是它的 **Coding 版本演化链**与**多客户端统一**，需要谨慎的是 **pro/ultra 记忆写入**，不该接的是「另立一套记忆事实库」。

---

## 1. 它是什么（一手核实，非二手转述）

| 项 | 值 | 来源 |
|---|---|---|
| 项目 | **Hy Memory 2.0**，腾讯混元（Hy Team） | GitHub `Tencent-Hunyuan/Hy-Memory` |
| 开源时间 | **2026-10-15**（模型卡同��，距今 6 天） | HF `tencent/Hy-Memory-30B-A3B` |
| 热度 | **1.1k star / 95 fork**（开源 6 天） | GitHub |
| License | **Apache-2.0**（无地区限制、无 MAU 条款） | GitHub + HF |
| SDK | `pip install hy-memory==2.0.3`（PyPI） | 项目文档 |
| 模型 | `tencent/Hy-Memory-30B-A3B` | HF |
| 论文 | arXiv **2610.22196**《Attributed RL for Long-Term Memory Writing》 | 模型卡 |
| 本机现状 | **OpenClaw 未安装** → 官方插件路线走不通，只能走 SDK | 实测 `command -v openclaw` |

### 模型规格（`config.json` 实读）

| 规格 | 值 |
|---|---|
| 架构 | `HYV3ForCausalLM`（`model_type: hy_v3`），**与旗舰 Hy3 同族** |
| 参数 | **30B 总 / ~3B 激活**，**128 experts，top-8** |
| 层数 / hidden | 48 / 2048 |
| max position | **262,144**（但 GGUF 上传者实测在 32K） |
| License | Apache-2.0 |

### 它**不是**记忆本身，是**记忆写入器**

记忆存在你自己控制的存储里：向量 **ChromaDB（默认）/ Qdrant / FAISS**，图 **Kuzu（默认）/ Neo4j**（ultra 模式），Working/Coding 元数据用本地 **SQLite**。模型只负责「决定什么该写进去、旧条目怎么被更新」。
**这个设计本身是优点**——「忘掉我的地址」= 跑一条 DELETE，能看见行消失，而不是埋在权重里。

### 三类记忆场景

| 场景 | 机制 | LLM 调用 |
|---|---|---|
| **Chat 记忆** | L1–L7 层级：原始对话 → 原子事实 → 会话摘要 → 心理模型 → 前瞻意图 | lite/pro/ultra 三档 |
| **Working 记忆** | 会话事实 + 可复用经验双层；经验写入需过**价值阈值** | pro 起 |
| **Coding 记忆** | **只记代码坐标不粘代码**；装饰器挂载每次修订的**真实 diff** → 版本演化链 | 链存储本身零 LLM |

---

## 2. 关键更正：模型**能**本地跑（我最初判断错了）

BF16 原版 60GB 确实跑不动，但**有量化版**：

| 构建 | 体积 | 备注 |
|---|---|---|
| BF16 原版 | ~60 GB | 官方 vLLM 路径，需 80GB 卡 |
| GGUF Q8_0 | 32.0 GB | |
| GGUF Q5_K_M | **21.4 GB** | |
| GGUF Q4_K_M | **18.2 GB** | **24GB GPU / 32GB Mac 是现实底座** |
| **MLX mixed 4/6-bit** | **~17 GB** | Apple Silicon |

- **llama.cpp**：mainline 已支持 `hy_v3`（PR #25395，**release b9993 起**），旧版本不认识该架构
- **Ollama 也可直接跑**：`ollama run hf.co/rapatsky/Hy-Memory-30B-A3B-GGUF:Q4_K_M`
- **MLX 社区构建**：`hermitdave/Hy-Memory-30B-A3B-MLX-Mixed4-6`，用 stock `mlx-lm` 加载
- **社区实测：M3 Max 64GB → ~65 tok/s 解码，70/70 事实召回**（MLX 构建，perplexity 距 8-bit 0.94% 以内）

### 对你现有机器的匹配度（实测）

| 机器 | 结论 |
|---|---|
| **Mac Studio M5 Max 64GB** | ✅ **最佳落点**：MLX ~17GB 或 Q5_K_M 21.4GB 轻松装下；已有 omlx:8000（MLX 生态现成） |
| M4 mini 24GB | ⚠️ Q4_K_M 18.2GB 勉强放得下，但 mini 今天刚定为主控，**别压** |
| Y7000P RTX 4070 8GB | ❌ 装不下（底座 24GB） |
| MBP | ❌ 不建议（且此刻人在单位） |

### embedding 端点：**双端都已就绪**

hy-memory 官方要求 1024 维 embedding（推荐 `bge-m3`）。实测你的两端**都有**：

| 端点 | 模型 | 状态 |
|---|---|---|
| mini `ollama:11434` | `bge-m3:latest` | ✅ OpenAI 兼容已验证（`/v1/embeddings` 返回"model not found"=路由正常，需带对模型名） |
| studio `omlx:8000` | `bge-m3-mlx-4bit`、`Qwen3-Embedding-8B-4bit-DWQ`、`embeddinggemma-2-8bit` | ✅ |
| mini `omlx-embed:18700` | — | ❌ `/v1/embeddings` 返回 404 `not_found`，**不是标准 OpenAI embeddings 路径**，不可直接用 |

→ **写入模型 + embedding 全部可以本地化，全链路不出境。**

---

## 3. 评测真相（别被"超过 Opus 5"带偏）

厂商 headline（只换写入模型，答案模型 / 评判 / 检索全部固定）：

| 记忆写入模型 | 六基准均值 |
|---|---|
| **Hy-Memory-30B-A3B** | **54.02** |
| Claude Opus 5 | 53.43 |
| DeepSeek V4.1 Flash | 49.73 |
| Qwen3.6-35B-A3B | 47.51 |
| Qwen3-30B-A3B | 39.81 |

**必须打折看的三点：**
1. **只领先 Opus 5 0.87 分**，且是 **20% 子样本** + **腾讯自己的 harness 与 judge** → 社区评价："earned the right to be tested, not the right to be believed."
2. **真正的价值在另一半**：对比你本来会用的便宜替代品 `Qwen3-30B-A3B` 是 **+11 分** —— 这才是换不换的理由。
3. **社区实测警告**：34 个英文对话 68/68 合法 JSON，但**英文只有 23/34 严格成功**，失败模式是「**重复事实、过度存储、未经支持的推断**」。→ **上线前必须用自己的真实对话测，这一步不能省。**

---

## 4. 与你现有三层记忆的关系（**这是最关键的判断**）

实测你已有的记忆层：

| 层 | 实现 | 性质 |
|---|---|---|
| **mavis memory** | `~/.minimax/memory/user.md`（4.4KB）+ `tracking/*.json` | **人工策展 markdown**，单文件、可读、可 diff |
| **LifeOS MEMORY** | `~/.claude/LIFEOS/MEMORY/` — KNOWLEDGE / LEARNING / OBSERVABILITY / SECURITY / SKILLS / STATE / VOICE / WORK（8 子域） | **用户记录**，唯一权威 |
| **Documents 工作区** | 工作区内记忆相关 | 同上 |

**hy-memory 存的是「模型推断出的」原子事实 / 心理模型 / 前瞻意图 —— 性质是推断产物，不是你确认过的事实。**

→ **三者不是替代关系，不能合并成一个库。**
- **SSOT 仍在** LifeOS MEMORY（唯一权威）+ mavis memory（Agent 层）
- hy-memory 只能是**旁路的写入器 + 检索索引**：它写出的条目**必须回到既有 SSOT 复核**才生效

这直接命中你 2026-06-19 定的判断框架：
> 「跨域能力 = KEMS 机制（M-xxx），**不是域**」「同类信息分散在多域 OK，**集中反而违反 SSOT**（易变双源）」

---

## 5. 红线对撞：必须分域分档

仓库红线：**单位业务数据不进本体系任何节点**；worker 协议层拒收 `unit-restricted` / `home-private`。

pro/ultra 模式会把记忆内容发给 LLM 端点 → **直接对撞**。解法是**分档使用**：

| 域 | 允许档位 | 端点 | 出境 |
|---|---|---|---|
| **单位实验网相关记忆** | **仅 lite**（零 LLM 调用，纯向量检索） | 本地 `bge-m3` | ❌ 不出境 |
| **家庭域** | lite / pro / ultra | **studio 本地 omlx / MLX** | ❌ 不出境 |
| 公开语料 | 任意 | 可用公网 API（混元 TokenHub / SiliconFlow） | ✅ |

另：`hy-memory[rerank]` 的本地多语言 cross-encoder rerank 也是本地的 → 可用。

---

## 6. 接入建议（按你既有原则排序）

### ✅ 推荐接（1）：**Coding 记忆的版本演化链** —— 最对症

- **直击你的真痛点**：三条 agent 线在同一工作树并发写入；`101.fw` 在 00:20:17 被加 `policy_out: DROP`，直到 08:00 才发现、至今不知道是不是你做的
- **零 LLM 调用** → 天然不出境，无需分域妥协
- 只存代码坐标（文件/函数/分支）+ 每次修订的真实 diff，**不粘代码**
- **与 git 不冲突**：git 管已提交，chain 管**未提交改动**与**跨工具跨会话**——正是 git 的盲区
- 链粒度 = 一个文件的一个函数的一个块在一个分支上，由 `user_id` + `workspace_id` 隔离

### ✅ 推荐接（2）：**多客户端会话统一（MemHub 方向）**
你有 40+ omostation 客户端 + 多 agent 会话历史分散。**但本机 OpenClaw 未安装** → 官方插件路线不通，要么装 OpenClaw，要么走 SDK 自己接。

### ⚠️ 谨慎接（3）：Chat / Working 的 **pro / ultra 写入**
- 收益：写入质量比通用 LLM 好（对比 Qwen3-30B-A3B +11 分）
- 代价：产出是**推断事实** → 与 SSOT 双源；需分域防出境
- **前置**：先用自己的真实对话做评测（社区 23/34 严格成功率说明这步不能省）

### ❌ 不接：把 hy-memory 当**新的记忆 SSOT**
与你的判断框架直接冲突，且会与 LifeOS MEMORY 形成双源漂移。

---

## 7. 落地成本

| 项 | 成本 / 说明 |
|---|---|
| 模型下载 | MLX ~17GB（或 Q5_K_M 21.4GB）→ studio 内置 926GB + 外接盘，充裕 |
| SDK 安装 | `pip install hy-memory==2.0.3`，依赖重（Chroma/Kuzu）→ **独立 venv，不进 `ops_engine` venv** |
| 写入模型服务 | studio 起 `mlx_lm.server --model <hy-memory-mlx> --port <新端口>`，把 `MEMORY_LLM_BASE_URL` 指过去 |
| embedding | **现成**：studio `omlx:8000` 的 `bge-m3-mlx-4bit`（1024 维） |
| 存储 | ChromaDB（向量）+ Kuzu（图）+ SQLite，元数据 |
| **评测集（不可省）** | 从你自己的真实对话抽 30–50 条，人工标注期望事实，比对**抽取准确率 / 重复率 / 过度存储率**三指标 |
| 合规 | 单位域数据只入 lite；每条记忆记录来源域 |

---

## 8. 建议的下一步（**零风险，且不需要现在决定接不接**）

**第一步：离线可行性验证**（不接任何既有记忆层）
1. studio 起 `hy-memory` 的 MLX 构建（独立端口，不碰现有 8000）
2. 用 30 条你自己的真实对话跑抽取，人工比对三指标
3. **同时**验证一次 Coding 链：给本仓挂装饰器，看它能否捕获「`101.fw` 那类改动」的归属

**验证通过**再考虑接 Coding 链（零 LLM、最干净）；Chat/Working 写入放最后。

**本轮未做的事**：未安装 hy-memory、未下载模型、未改 mavis memory / LifeOS MEMORY / 任何既有记忆层、未动 `config/` 或 `ops_engine` 配置。
