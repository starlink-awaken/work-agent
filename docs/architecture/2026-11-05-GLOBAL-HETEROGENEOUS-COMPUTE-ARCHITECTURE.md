---
schema: md/v1
status: active
lifecycle: draft
owner: governance-team
last-reviewed: 2026-11-05
type: architecture
title: 全域两地七节点异构算力与多模态矩阵架构设计规范
---

# 全域两地七节点异构算力与多模态矩阵架构设计规范

> **文档标识**：`docs/architecture/2026-11-05-GLOBAL-HETEROGENEOUS-COMPUTE-ARCHITECTURE.md`  
> **编制时刻**：2026-11-05 16:50 CST  
> **覆盖范围**：两地全域物理节点（MBP、单位 Studio、家庭 Studio、Mac mini、单位 i9、Windows Y7000P、云端 Bot）的软硬件分工、存储分级、智能网络调度与多模态服务矩阵。

---

## 1. 架构愿景与设计准则

面对由 **Apple Silicon（Metal 4 / 统一内存）**、**Intel 高性能多核 CPU**、**NVIDIA CUDA 专用张量算力** 以及 **云端边缘 Linux** 组成的复杂多节点环境，传统“各用各的、各自下载模型、手工换 IP”的方式极易引发：
- 内存与 Swap 爆满（如 Mac mini 曾被挤占 31.5GB Swap）；
- 模型冗余下载（数百 GB 权重在各机重复沉降）；
- 笔记本高温与发热（本地跑大规模测试与编译耗尽电量）；
- 算力特性错配（在 Mac Metal 上慢速跑扩散生图，或在 CPU 上慢速跑 OCR）。

本架构确立 **“分层自治、能力特化、单母库流转、网关透明分流”** 四大原则，将分散算力编织为有机统一的**“全域超算网格”**。

---

## 2. 硬件拓扑与全域资源台账

经 live 探活与逐机规格校验，全域硬件资源明细如下：

```mermaid
graph TD
    subgraph Mobile ["👑 移动主脑指挥台"]
        MBP["mbp-master<br/>Apple M5 Max (18核)<br/>128GB 统一内存 · 40核 Metal 4<br/>127.0.0.1:18080 多维智能网关"]
    end

    subgraph HomeLab ["🏠 家庭私域机群 (Home Lab)"]
        HomeStudio["studio-home-01<br/>Apple M5 Max (18核)<br/>64GB 统一内存<br/>1.9TB SHAREDMODEL (849G母库)"]
        MiniHome["mini-home-01<br/>Apple M4 Pro (12核)<br/>24GB 统一内存 (273GB/s)<br/>7×24 向量与控制中枢"]
        WinY7000P["win-y7000p-01<br/>Intel i7 + RTX 4070 (8G CUDA)<br/>CUDA 视觉 / OCR / 语音工场"]
    end

    subgraph UnitLab ["🏢 单位个人实验集群 (Unit Lab)"]
        UnitStudio["unit-studio-01<br/>Apple M5 Max (18核)<br/>64GB 统一内存<br/>931GB NVMe Model 高速盘<br/>Splash :8001 + oMLX :8000"]
        ComputeI9["compute-i9-01<br/>Intel i9-14900HX (32核 5.1GHz)<br/>32GB DDR5 · 435GB SSD 空闲<br/>Docker 云 + 192.168.77.0/24 穿透"]
        LabEdge["bot-01 ~ bot-08 / 实验子机<br/>Linux 爬虫 / 隔离沙箱矩阵"]
    end

    subgraph Cloud ["☁️ 云端边缘"]
        CloudBot["bot-01 (云端 Debian)<br/>16GB 内存 · 独立公网 IP<br/>Webhook / 反向代理"]
    end

    MBP <==>|"Tailscale WireGuard Mesh (29ms)"| HomeLab
    MBP <==>|"局域网 (8.4ms) / Tailnet"| UnitLab
    HomeLab <==>|"两地 P2P 直连"| UnitLab
    Cloud <==>|"公网隧道"| HomeLab
```

### 全域硬件规格台账

| 节点标识 | 芯片/CPU 规格 | 内存/显存 | 核心存储配置 | 核心常驻服务与端口 |
| :--- | :--- | :--- | :--- | :--- |
| **`mbp-master`** | Apple M5 Max (18核) | 128 GB 统一内存 | 2 TB NVMe SSD | `omlx-smart-gateway` (:18080), 随身开发环境 |
| **`unit-studio-01`** | Apple M5 Max (18核) | 64 GB 统一内存 | 931 GB NVMe Model 盘 | `Splash` (:8001), `oMLX` (:8000), `code-server` (:3000) |
| **`studio-home-01`** | Apple M5 Max (18核) | 64 GB 统一内存 | 1.9T 挂载盘 (849G母库) | `oMLX` (:8000), 全量模型资产主仓 |
| **`mini-home-01`** | Apple M4 Pro (12核) | 24 GB 统一内存 | 512 GB SSD | `Ollama` (:11434, bge-m3), `LM Studio` (:1234), Mihomo (:7890) |
| **`compute-i9-01`** | Intel i9-14900HX (32核) | 32 GB DDR5 | 466 GB SSD (435G空闲) | `Docker` (:2375/ssh), 32核编译执行器, Subnet Router |
| **`win-y7000p-01`** | Intel i7 + RTX 4070 | 16G RAM + 8G GDDR6 | 1 TB NVMe SSD | `LM Studio` (:1234, glm-ocr, qwen-image, whisper-turbo) |
| **`bot-01`** | AMD64 4 核 | 16 GB 内存 | 100 GB 云硬盘 | Telegram/飞书 Bot, Webhook 接收器, 公网反代 |

---

## 3. 五层分工与能力特化矩阵 (Functional Tiers)

```
┌─────────────────────────────────────────────────────────────┐
│ L4 移动主脑指挥层: mbp-master (M5 Max 18核 / 128GB)           │
│    • 127.0.0.1:18080 多维智能网关                            │
│    • 离线极端场景 70B~120B 大模型 100% 独立承载                 │
├─────────────────────────────────────────────────────────────┤
│ L1 两地大模型推理枢纽 (Inference Fabric)                    │
│    • unit-studio-01: Splash :8001 (100+ tok/s 极速代码推理)  │
│                      oMLX :8000 (多模态/语音/Embedding全矩阵)│
│    • studio-home-01: 849GB 全量模型母库 (Master Registry)     │
├─────────────────────────────────────────────────────────────┤
│ L2 32核高并发重任务计算工场 (Compute Factory)               │
│    • compute-i9-01: 32核 5.1GHz i9-14900HX + 32GB DDR5      │
│                     i9-run 一键卸载大规模编译/pytest/Docker  │
├─────────────────────────────────────────────────────────────┤
│ L3 专项 NVIDIA CUDA 多模态加速工场 (CUDA Studio)            │
│    • win-y7000p-01: RTX 4070 8GB GDDR6 Tensor Cores        │
│                     glm-ocr (10x加速) / qwen-image-2.1      │
│                     faster-whisper (150x 极速转写)          │
├─────────────────────────────────────────────────────────────┤
│ L0 7×24 永续控制中枢与语义向量中心 (Semantic Core)          │
│    • mini-home-01: Ollama :11434 (bge-m3 独占向量化 5ms)     │
│                    LM Studio :1234 (Qwen3-0.6B 轻量小脑)    │
│                    Mihomo 出海 SSOT / fleet-ops 巡检调度器   │
│    • bot-01: 云端边界 Webhook / 消息分发                    │
└─────────────────────────────────────────────────────────────┘
```

### 各层关键规则与契约

1. **Mac mini 运行戒律**：
   - 严禁在 `mini-home-01` 驻留 14B 以上大模型；
   - 内存上限守护：Ollama (`bge-m3`) 锁定 2.5GB 显存，LM Studio (`Qwen3-0.6B`) 锁定 1GB 显存，为系统与网络代理常驻保留 >20GB 裕量，彻底根绝 Swap 积攒。
2. **Y7000P CUDA 专精原则**：
   - 不跑常规长文本 Chat，专注负责利用 Tensor Core 优势明显的**视觉 OCR (`glm-ocr`)**、**图像绘制 (`qwen-image-2.1`)** 与 **音频转写 (`whisper-large-v3-turbo`)**。
3. **i9-14900HX 纯粹算力卸载**：
   - 不跑长期驻留大模型，保持 30GB 内存与 32 个核心处于“0 负载冷态”，随时接收笔记本通过 `i9-run` 派发的百秒级突发高并发构建。

---

## 4. 存储架构：三级资产流转模型 (Storage Tiering)

为保障存储不浪费、同步高速度，确立严格的母子库流转机制：

```mermaid
flowchart LR
    Master["🏠 家庭 Studio (母库 Tier 0)<br/>/Volumes/SHAREDMODEL/lmstudio/<br/>849GB SOTA 权重主仓"]
    UnitCache["🏢 单位 Studio (高速缓存 Tier 1)<br/>/Volumes/Model/models/<br/>931GB NVMe 高频主力池"]
    MBPCache["💻 MBP (移动精简 Tier 2)<br/>内部 SSD 零膨胀<br/>仅保 1~2 个离线应急小模型"]

    Master ==>|"sync-models (29ms WireGuard 直传)"| UnitCache
    Master -.->|"差旅前按需同步"| MBPCache
    UnitCache -.->|"局域网极速回传"| MBPCache
```

- **母库 (Tier 0)**：`studio-home-01:/Volumes/SHAREDMODEL`，保存全量冷热权重（包括 MLX、GGUF、Splash 打包格式、TTS、Vision）。
- **生产缓存 (Tier 1)**：`unit-studio-01:/Volumes/Model`，只从母库拉取当前生产所需的 5~8 个顶尖主力（如 `Qwen3.8-27B-Splash`, `Qwen3-Coder-Next`, `GLM-4.7-Flash`, `bge-m3`）。
- **随身精简 (Tier 2)**：`mbp-master` 内部硬盘不存大文件，通过网络智能网关消费全网算力。

---

## 5. 网络拓扑与多维意图智能网关 (`127.0.0.1:18080`)

### 1. 唯一门面原则
所有 AI 客户端（Cursor、Claude Code、OpenCode、AetherForge Swarm、CLI 脚本）**永久配置 API 端点为 `http://127.0.0.1:18080/v1`**。

### 2. 意图分流路由逻辑表

```mermaid
flowchart TD
    Req["客户端请求<br/>http://127.0.0.1:18080/v1"] --> Parse{"请求特征解析"}
    
    Parse -->|"/v1/embeddings"| MiniEmbed["🍏 mini-home-01 :11434<br/>(bge-m3 语义向量 5ms)"]
    Parse -->|"model ~ ocr / glm-ocr"| Y7000OCR["💻 win-y7000p-01 :1234<br/>(glm-ocr CUDA 10x加速)"]
    Parse -->|"/v1/images/*"| Y7000Img["💻 win-y7000p-01 :1234<br/>(qwen-image 1~2秒出图)"]
    Parse -->|"model ~ whisper / tts"| UnitAudio["🏢 unit-studio-01 :8000<br/>(oMLX 语音矩阵)"]
    Parse -->|"代码/推理 Qwen3.8 / 默认"| RouteCheck{"当前物理网络环境"}

    RouteCheck -->|"在单位局域网"| UnitSplashLAN["🏢 unit-studio-01 :8001<br/>(Splash 100+ tok/s · 8.4ms)"]
    RouteCheck -->|"在家庭 / 外网"| UnitSplashTS["🏢 unit-studio-01 :8001<br/>(Tailscale 隧道 · 29ms)"]
    RouteCheck -->|"完全断网"| MBPOffline["💻 mbp-master 本机<br/>(128G 离线大模型兜底)"]
```

---

## 6. 统一工程运维与 CLI 工具链规范

整个机群的日常操作全部收敛至四个标准化 CLI 工具：

| 运维场景 | 统一入口命令 | 底层实现机理 |
| :--- | :--- | :--- |
| **大模型跨域同步** | `sync-models copy-to-unit <model>`<br/>`sync-models warehouse` | 走 29ms Tailscale WireGuard P2P 隧道，自动索引 849GB 母库，零压缩断点续传 |
| **32 核算力一键卸载** | `i9-run status`<br/>`i9-run sync-run [--pull] "<cmd>"`<br/>`i9-run docker <args>` | 自动增量 rsync 过滤工程至 i9 `/root/offload`，调用 32 个 5.1GHz 核心并发执行并按需回传 |
| **机群统一巡检与监控** | `fleet-ops` + 状态栏 SwiftBar | 周期异步探活 22 个节点，自动识别异常并提供一键静音/标记恢复 |
| **Agent 本地极速直连** | `splash claude`<br/>`claude-splash` | 自动配置 Claude Code 环境变量指向本地 18080 智能网关 |

---

## 7. 演进实施路线图 (Phased Roadmap)

1. **P0（立即实施）：Splash 极速推理网格落地**
   - 将 `Qwen3.8-27B-Splash` (16G) 从家庭 Studio 灌装至单位 Studio 外置盘；
   - 部署单位 Studio `com.local.work-agent.studio-splash.plist`（8001 端口）；
   - 更新 18080 网关端点，日常 AI 编程吞吐立达 100+ tokens/s。
2. **P1：Mac mini 向量检索中枢挂接**
   - 在 18080 网关中增加 `/v1/embeddings` 路由，默认转发至 `mini-home-01:11434`，实现知识检索 5ms 极速召回。
3. **P2：Y7000P CUDA 视觉与 OCR 接入**
   - 固化 Y7000P 开机启动与 Tailscale 常驻策略，将 `glm-ocr` 与图像生成路由接通。
4. **P3：i9 算力工场模板固化**
   - 在 `compute-i9-01` 上构建并固化 Python、Node、Rust 构建缓存，完成复杂单测一键委托。
