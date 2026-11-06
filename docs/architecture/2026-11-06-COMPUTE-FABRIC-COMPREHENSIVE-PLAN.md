---
schema: md/v1
status: active
lifecycle: production
owner: architecture-team
last-reviewed: 2026-11-06
type: architecture
title: 全局两地七节点异构算力体系全面规划与终极实施方案
---

# 全局两地七节点异构算力体系全面规划与终极实施方案

> **文档标识**：[`docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md`](file:///Users/xiamingxing/Project/work-agent/docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md)  
> **制定时刻**：2026-11-06 10:15 CST  
> **权威依据**：
> 1. `~/mac-local-ai-task-2026-10-12` 历史实测台账（[`FINAL_REPORT.md`](file:///Users/xiamingxing/mac-local-ai-task-2026-10-12/reports/FINAL_REPORT.md)、[`R3_FINAL_TABLE.md`](file:///Users/xiamingxing/mac-local-ai-task-2026-10-12/reports/R3_FINAL_TABLE.md)、[`CLASS_COMPARISON.md`](file:///Users/xiamingxing/mac-local-ai-task-2026-10-12/reports/CLASS_COMPARISON.md)）
> 2. `2026-11-06` 全网实机探针与实测结果（[`2026-11-06-FLEET-VERIFICATION-TEST-SCORECARD.md`](file:///Users/xiamingxing/Project/work-agent/reports/2026-11-06-FLEET-VERIFICATION-TEST-SCORECARD.md)）
> **规划覆盖**：移动指挥端、两地双 Mac Studio、常驻 Mac mini、Windows CUDA 专用机、32核 Linux 编译机、云端中继节点的完整软硬件、存储、模型分层、网络与调度工程化落地。

---

## 一、 顶层架构愿景与设计哲学

在个人工程与智能体体系演进中，拥有 **Apple Silicon（Metal 4 / 统一内存）、Intel i9 32核高频 CPU、NVIDIA RTX 4070 专用 CUDA GPU 以及云端 Linux** 的异构物理硬件。

过去各设备割裂运行，面临四大历史痛点：
1. **内存与 Swap 风暴**：Mac mini（24G）曾因试图常驻 87GB 大模型，导致常态 Swap 飙升至 **15.6GB / 16.4GB**，引发全系统假死；
2. **盲目追求速度指标（速度陷阱）**：历史测试证明 MoE 激活 3B 类模型（118~154 tok/s）在困难代码题中全军覆没（陷入复读或 >32K 失控思考截断），而 ≤10B 小模型在工具调用上经常出现解析崩溃（0/20 ~ 15/20）；
3. **存储与权重冗余沉降**：多台机器重复下载数百 GB 模型，缺乏统一权威母库和快速流动管道；
4. **控制端负载过重**：MBP 作为随身办公笔记本，若本机承担大模型编译与密集测试，会导致风扇高转、严重发热与电池断崖。

### 核心设计原则
- **专机专职、物理隔离**：大模型、嵌入向量、CUDA 视觉、多核编译严格在物理设备间解耦；
- **27B 稠密为主力，彻底杜绝小模型当主力**：吸纳 10-12 实测硬结论，Agent 主力严格锁定 27B~31B 稠密 SOTA；
- **单母库中心，高速管线流转**：以家庭 Studio 849GB 仓库为全域 Single Source of Truth，单位 Studio NVMe 充当热缓存，以 29ms P2P 隧道随需调配；
- **智能网关毫秒分发，透明感知**：控制端仅需请求 `http://127.0.0.1:18080/v1`，底层根据网络拓扑自适应切换 LAN (0.8~6.8ms) 与 Tailscale P2P (28~31ms)。

---

## 二、 全局两地七节点硬件拓扑与角色台账

```mermaid
graph TB
    subgraph Controller ["👑 移动主脑指挥中枢"]
        MBP["mbp-master<br/>M5 Max 18核 / 128GB 统存 / 40核 Metal 4<br/>智能网关 127.0.0.1:18080 · Fleet-Ops 编排"]
    end

    subgraph UnitLab ["🏢 单位实验集群 (Unit Lab)"]
        UnitStudio["unit-studio-01<br/>M5 Max 18核 / 64GB 统存<br/>931GB NVMe 高速模型盘 (/Volumes/Model)<br/>🔥 生产级代码推理主力: Qwen3.8-27B-Splash<br/>服务: Splash :8001 / oMLX :8000"]
        ComputeI9["compute-i9-01<br/>Intel i9-14900HX (32核 @ 5.1GHz) / 32GB RAM<br/>430GB NVMe 空闲 · Docker 容器集群<br/>⚡ 32核高并发编译/测试卸载 (i9-run 0.3s)"]
    end

    subgraph HomeLab ["🏠 家庭私域集群 (Home Lab)"]
        HomeStudio["studio-home-01<br/>M5 Max 18核 / 64GB 统存<br/>4.8TB 外置阵列 (1.9T SHAREDMODEL 已用849G)<br/>📚 全域模型总库 / 离线长考攻坚 / LM Studio"]
        MiniHome["mini-home-01<br/>M4 Pro 12核 / 24GB 统存 (273GB/s)<br/>Swap 0.00MB · 7x24 常驻语义记忆核<br/>🧠 bge-m3:latest (1024维 120ms) / 出口网关"]
        WinY7000P["win-y7000p-01<br/>Intel CPU + NVIDIA RTX 4070 (8GB GDDR6)<br/>CUDA 独占视觉/语音/OCR工坊<br/>👁️ glm-ocr / qwen-image / whisper-v3"]
    end

    subgraph CloudZone ["☁️ 云端边缘"]
        CloudBot["bot-01<br/>4核 Linux (Debian) / 独立公网 IP<br/>云端 Webhook / 异地中继仲裁"]
    end

    MBP <==>|"办公 LAN (6.8ms) / TS"| UnitStudio
    MBP <==>|"办公 LAN (0.8ms)"| ComputeI9
    MBP <==>|"WireGuard P2P (28ms)"| MiniHome
    MBP <==>|"WireGuard P2P (29ms)"| HomeStudio
    MBP <==>|"WireGuard P2P (31ms)"| WinY7000P
    HomeStudio <==>|"sync-models P2P 高速管线"| UnitStudio
```

### 全域物理资产台账

| 节点标识 | 处理器与内存 | 存储配置 | 网络通道 | 核心职能定位 | 状态与时延 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`mbp-master`** | M5 Max (18核) / 128GB 统存 | 2TB 内部 SSD | 本地控制台 (`192.168.77.100`) | 智能网关 (`:18080`)、本地会话驱动、开发入口 | 本机 (0 ms) |
| **`unit-studio-01`** | M5 Max (18核) / 64GB 统存 | 1TB 内部 + **931GB NVMe** 外置盘 | 办公 LAN (`192.168.77.112`) / TS (`100.124.50.75`) | **生产级代码推理主力站**、Splash 原生引擎、oMLX | **6.8 ms** (LAN) |
| **`studio-home-01`** | M5 Max (18核) / 64GB 统存 | 1TB 内部 + **4.8TB 外置阵列** (1.9T 仓库) | 家中 LAN / TS (`100.74.244.58`) | **全域 SOTA 模型总库 (849GB)**、离线深度考题攻坚 | **29 ms** (P2P) |
| **`mini-home-01`** | M4 Pro (12核) / 24GB 统存 (273GB/s) | 512GB 内部 SSD | 家中 LAN / TS (`100.64.110.118`) | **7x24 常驻语义记忆向量核** (`bge-m3`)、出口网关 | **28 ms** (P2P) |
| **`compute-i9-01`** | i9-14900HX (32核 5.1GHz) / 32GB | 512GB NVMe (430GB 空闲) | 办公 LAN (`192.168.77.109`) / TS (`100.99.19.109`) | **32核重度 CPU 编译/测试卸载** (`i9-run`)、Docker | **0.8 ms** (LAN) |
| **`win-y7000p-01`** | Intel CPU + **RTX 4070 (8GB GDDR6)** | 1TB NVMe | 家中 LAN / TS (`100.64.43.36`) | **CUDA 独占视觉/语音/OCR 专用工坊** | **31 ms** (P2P) |
| **`bot-01`** | 4核 Linux (Debian) / 8GB | 40GB 云盘 | 公网 / TS (`100.99.63.14`) | 外部 Webhook 接收、中继跳板、健康仲裁 | **18 ms** (BJC) |

---

## 三、 基于实测硬数据的模型选型与承载分工 (Model Allocation Matrix)

结合 `mac-local-ai-task-2026-10-12` 历史测试基准与最新实测，确立严格的模型承载分级：

```text
[分层规划]
  ├─ Tier 1: 生产级 Agent 主力 (Qwen3.8-27B-Splash / Swift1.5)  ==> unit-studio-01 (64G NVMe)
  ├─ Tier 2: 复杂长上下文工程攻坚 (Qwen3-Coder-Next 27B / 64K)  ==> studio-home-01 & unit-studio-01
  ├─ Tier 3: 离线长考做题王 (Gemma-4-31B-QAT, 困难 4/4)          ==> studio-home-01 (离线异步)
  ├─ Tier 4: 7x24 向量记忆引擎 (bge-m3:latest, 1024维)          ==> mini-home-01 (0 Swap)
  ├─ Tier 5: 专用 CUDA 视觉/OCR/语音工坊 (glm-ocr, whisper, image) ==> win-y7000p-01 (RTX 4070)
  └─ Tier 6: 32核高并发编译/测试套件执行                         ==> compute-i9-01 (0.3s i9-run)
```

### 1. 生产级 Agent 主力（单位 Mac Studio 独占驻留）
- **核心模型**：`Qwen3.8-27B-Splash` (17.38GB yuzu 4bit + DFlash2 投机解码层 + ANE 预填优化)
- **实测性能**：简单档 **20/20 满分**，困难档 **4/4 满分**（历史 R2），回路速度 **53.1 tok/s**，纯解码 **63.11 tok/s**，TTFT 仅 **0.24 秒**。
- **驻留保障**：独占使用 `/Volumes/Model` 931GB NVMe 高速盘，享受 64GB 统一内存全量驻留，杜绝历史流式换页损耗。

### 2. 复杂工程与长上下文攻坚（双 Studio 互备）
- **核心模型**：`Qwen3-Coder-Next` (27B 5bit / GGUF，支持 65536 真实上下文)
- **实测表现**：原生支持 Responses 与 Messages 协议，真客户端（Codex CLI、Claude Code）测试 4/4 完美通过。

### 3. 离线慢工做题王（家庭 Mac Studio 离线专用）
- **核心模型**：`gemma-4-31b-qat` (GGUF Q4_0, 18.85GB)
- **实测表现**：困难档 4/4 唯一稳解全部难题的模型；虽然解码速度偏慢（17 tok/s），但在不赶时间的离线深思考、架构审查任务中是绝对王牌。

### 4. 7x24 向量记忆与语义检索（Mac mini M4 Pro 独占）
- **核心模型**：`bge-m3:latest` (Ollama 托管，1024 维 Dense 向量)
- **实测性能**：跨网热调用时延仅 **120ms**，内存占用极低，**Swap 保持 0.00MB**。
- **设计红线**：严禁在 Mac mini 上加载超过 10GB 的对话大模型，将其作为纯粹、稳定的语义检索基座与家庭出口节点。

### 5. 专用 CUDA 视觉/语音/OCR 专用工坊（Windows Y7000P 独占）
- **核心模型**：`glm-ocr`（高精度表格与文档图结构还原）、`qwen-image-2.1`（高精度绘图与局部编辑）、`whisper-large-v3-turbo`（会议/音视频转写）。
- **实测状态**：RTX 4070 Laptop (8GB GDDR6)，空闲 6.8GB 显存，0% 负载，专供多模态 API 调用。

### 6. 32核高并发编译/集成测试（Compute-i9 独占）
- **核心能力**：Intel i9-14900HX 32 核心 / 32GB RAM / 430GB 空闲 NVMe。
- **实测性能**：`i9-run` 响应时延 **0.32 秒**，Docker 服务原生健康。本地 agent 运行大型测试套件、构建 Docker 镜像一律透明卸载至 i9，消除 MBP 发热。

---

## 四、 存储分级与模型极速流转管线 (3-Tier Storage & Sync Architecture)

```text
[全域存储层次规划]
Level 1: 实时推理盘 (Local Hot Cache)
  └─ unit-studio-01: /Volumes/Model/models (931GB NVMe, 现空闲 921GB)
     └─ 仅存放当前激活模型与投机草稿权重 (Qwen3.8-27B-Splash, Qwen3-14B)

Level 2: 全域 SOTA 权威总库 (Master Model Warehouse)
  └─ studio-home-01: /Volumes/SHAREDMODEL/lmstudio (1.9TB 总量, 已归档 849GB, 43 款模型)
     └─ 容纳所有量化级别、GGUF/MLX、投机草稿、多模态权重与原始 checkpoint
  └─ studio-home-01: /Volumes/MOVESPEED (1.9TB, 空闲 1.8TB 备用归档)

Level 3: 极速跨域传输管道 (sync-models Pipeline)
  └─ 基于 WireGuard P2P (29ms) + rsync/aria2 增量块传输
  └─ 内置校验指纹库、跨机符号链接自动建立与自愈
```

### 生产级同步命令标准
- **查看总库与当前机群清单**：`sync-models status`
- **查看 849GB 母库所有精选模型**：`sync-models warehouse`
- **一键从家庭总库同步至单位 NVMe**：
  ```bash
  sync-models copy-to-unit Qwen3.8-27B-Splash
  ```
- **从单位回流新微调/转换权重至家庭总库**：
  ```bash
  sync-models copy-to-home <model_name>
  ```

---

## 五、 网络通信与本地智能分发网关 (Zero-Hop Smart Gateway)

```mermaid
sequenceDiagram
    participant User as 开发者 / 本地 Agent (Claude Code / Codex)
    participant GW as 本地智能网关 (127.0.0.1:18080)
    participant LAN as 单位局域网 (192.168.77.112:8000)
    participant TS as Tailscale P2P (100.124.50.75 / 100.74.244.58)

    User->>GW: POST /v1/chat/completions
    GW->>GW: 动态探测 (LAN 时延 vs TS 时延)
    alt 位于单位网络 (LAN 可达)
        GW->>LAN: 转发请求 (时延 6.8ms)
        LAN-->>GW: 返回首字 (TTFT 0.24s, 63 tok/s)
    else 位于外部/家庭网络 (LAN 超时)
        GW->>TS: 故障转移至 Tailscale 隧道 (时延 29ms)
        TS-->>GW: 返回推理流
    end
    GW-->>User: 返回响应流 (调用方完全透明)
```

### 网关技术标准 (`~/.local/bin/omlx-smart-gateway.py`)
- **对外标准端点**：`http://127.0.0.1:18080/v1`
- **动态选路机制**：
  - 优先级 1：`unit-studio-lan` (`http://192.168.77.112:8000`，6.8ms)
  - 优先级 2：`unit-studio-ts` (`http://100.124.50.75:8000`，85ms)
  - 优先级 3：`studio-home-ts` (`http://100.74.244.58:8000`，29ms 互备)
- **协议透明转译**：兼容 OpenAI API、Anthropic Messages API 与 Responses API，适配本地所有 CLI 工具。

---

## 六、 实施与落地路线图 (Implementation Roadmap)

```mermaid
gantt
    title 全局算力体系工程落地路线图
    dateFormat  YYYY-MM-DD
    section 阶段 0: 基础设施验证
    全节点联通与实测记分卡归档       :done,    des1, 2026-11-05, 2026-11-06
    section 阶段 1: 推理主力投产
    Qwen3.8-27B-Splash 同步至单位 NVMe :active,  des2, 2026-11-06, 2026-11-06
    Splash 原生投机解码服务启动(:8001)  :         des3, after des2, 1d
    实测代码回路吞吐与验收               :         des4, after des3, 1d
    section 阶段 2: 智能网关演进
    网关接入 Splash/oMLX 双引擎热备   :         des5, after des4, 1d
    Codex / Claude Code 全量挂载      :         des6, after des5, 1d
    section 阶段 3: 多模态与重度卸载
    Y7000P CUDA 视觉端点集成接入       :         des7, after des6, 2d
    i9 32核编译与测试流程标准化       :         des8, after des7, 1d
```

### 详细步骤说明
1. **里程碑 1 (P0 即刻执行)**：下发指令 `sync-models copy-to-unit Qwen3.8-27B-Splash`，将 17.38GB SOTA 模型落盘单位 NVMe；
2. **里程碑 2 (P1)**：在单位 Mac Studio 启动 Splash 原生服务（绑定 `:8001`），配置 ANE 投机加速；
3. **里程碑 3 (P1)**：升级 `omlx-smart-gateway.py`，将默认路由指向 Splash `:8001`（oMLX `:8000` 作为 Fallback 备份）；
4. **里程碑 4 (P2)**：在 `agent-workflow` 与开发脚本中固化 `i9-run` 为构建/测试默认执行器，释放笔记本算力。

---

## 七、 运维守卫与防崩溃规程 (Guardrails & Observability)

1. **Swap 看门狗规范（杜绝历史 15.6GB Swap 重演）**：
   - 守护脚本每 60 秒轮询各节点 `vm.swapusage`；
   - 阈值设定：Mac mini 连续两次监测到 Swap > 512MB 即触发告警；Mac Studio Swap > 4GB 自动阻断新任务并清理悬挂缓存。
2. **全域监控大屏联动**：
   - 依托 `~/Project/fleet-ops/tools/collect.py` 定时巡检全网 23 个资产点；
   - 状态写入 `state.json`，在 Mac 菜单栏 SwiftBar 呈现两地 Studio、Mini、i9 与 Y7000P 的实时时延、核心负载与显存使用。
3. **安全与网络隔离红线**：
   - 严禁通过外网明文暴露 `:8000` / `:1234` / `:11434` 端口，必须全量通过 WireGuard/Tailscale 鉴权通信。

---
*编纂责任人：架构治理团队 (Antigravity Global Compute Fabric)*  
*版本：v2.0 终版规划方案*
