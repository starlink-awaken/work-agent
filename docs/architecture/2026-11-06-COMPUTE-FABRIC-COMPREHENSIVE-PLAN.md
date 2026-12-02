---
schema: md/v1
status: active
lifecycle: production
owner: architecture-team
last-reviewed: 2026-11-07
type: architecture
title: 全局两地异构算力体系规划与分阶段实施方案
---

# 全局两地异构算力体系规划与分阶段实施方案

> **文档标识**：[`docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md`](file:///Users/xiamingxing/Project/work-agent/docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md)  
> **制定时刻**：2026-11-06 10:15 CST  
> **方案输入资料（不是本方案的验收凭证）**：
> 1. `~/mac-local-ai-task-2026-10-12` 历史实测台账（[`FINAL_REPORT.md`](file:///Users/xiamingxing/mac-local-ai-task-2026-10-12/reports/FINAL_REPORT.md)、[`R3_FINAL_TABLE.md`](file:///Users/xiamingxing/mac-local-ai-task-2026-10-12/reports/R3_FINAL_TABLE.md)、[`CLASS_COMPARISON.md`](file:///Users/xiamingxing/mac-local-ai-task-2026-10-12/reports/CLASS_COMPARISON.md)）
> 2. `2026-11-06` 记分卡（[`2026-11-06-FLEET-VERIFICATION-TEST-SCORECARD.md`](file:///Users/xiamingxing/Project/work-agent/reports/2026-11-06-FLEET-VERIFICATION-TEST-SCORECARD.md)；其中同步命令记录为 `--dry-run`，部署小节却声称已复制；推理指标指向 Qwen3-14B，不能证明 Splash 吞吐或网关热备）
> **规划覆盖**：移动指挥端、两地 Mac Studio、常驻 Mac mini、Windows CUDA 专用机、24 核 / 32 线程 Linux 编译候选，以及尚未绑定具体实例的云端中继候选；覆盖软硬件、存储、模型分层、网络与调度的分阶段工程化落地。

> **证据边界（2026-11-07 订正）**：本文件中的拓扑、吞吐、磁盘、软件能力和客户端接入首先是目标设计或历史输入，不自动代表当前状态。原“七节点”是六个具名设备加一个未绑定的云端中继候选，不代表七个均已注册或验收。现场事实见本文第六节；未列出的节点连通、模型性能、跨引擎回退、资源派工和多模态服务均未验收。单位域清单中的 `bot-01` 是实验网 worker，不是云节点；fleet-ops 清单将云端 `muse` 标为 `unregistered`，最近记录的可达性证据为 2026-10-24 未能连接，当前可达性尚未复测，故不能把它绑定为已部署中继。只有带机器、时间、来源版本和可复核回执的现场读数，才可将相应项目从“规划/待核”改为“已验证”。

---

> **2026-11-07 部署规划续版**：用户确认双Studio已均搬到单位，新主机未到，家庭Mini/HA暂不迁移。保留原异构资源池与中心架构；本页“两地Studio/家庭Studio主库”的旧目标及下方历史拓扑不再作为未来放置指令，具体顺序与冲突处理见[家庭单位v3整合](infrastructure-landscape/HOME_OFFICE_V3_INTEGRATION.md)。未确认模型主库、端点、启动或备份状态；既有实测保留原时刻。

## 一、 顶层架构愿景与设计哲学

在个人工程与智能体体系演进中，整合 **Apple Silicon（Metal 4 / 统一内存）、Intel i9-14900HX（24 核 / 32 线程）、NVIDIA RTX 4070 CUDA GPU** 等异构设备；云端中继仍是待选实例的目标角色。

过去各设备割裂运行，面临四大历史痛点：
1. **内存与 Swap 风暴**：Mac mini（24G）曾因试图常驻 87GB 大模型，导致常态 Swap 飙升至 **15.6GB / 16.4GB**，引发全系统假死；
2. **盲目追求速度指标（速度陷阱）**：历史测试证明 MoE 激活 3B 类模型（118~154 tok/s）在困难代码题中全军覆没（陷入复读或 >32K 失控思考截断），而 ≤10B 小模型在工具调用上经常出现解析崩溃（0/20 ~ 15/20）；
3. **存储与权重冗余沉降**：多台机器重复下载数百 GB 模型，缺乏统一权威母库和快速流动管道；
4. **控制端负载过重**：MBP 作为随身办公笔记本，若本机承担大模型编译与密集测试，会导致风扇高转、严重发热与电池断崖。

### 核心设计原则
- **专机专职、物理隔离**：大模型、嵌入向量、CUDA 视觉、多核编译严格在物理设备间解耦；
- **27B 稠密主力候选**：历史材料支持评估 27B~31B 稠密模型；模型选择、服务准入和当前性能仍须逐项验收；
- **单主库目标与高速流转**：双 Studio 已按用户确认集中单位；模型归档主库与热缓存按当前实际存储、独立备份及域许可重新核定，不沿用家庭 Studio 长期留家的目标；
- **智能网关目标**：规划由受管入口按网络拓扑选择 LAN 或 Tailscale 路径；端点、时延及透明切换均为历史输入或目标能力，受管路由尚未验收。

---

## 二、 两地已具名设备与云端中继候选拓扑

```mermaid
graph TB
    subgraph Controller ["👑 移动主脑指挥中枢"]
        MBP["mbp-master<br/>M5 Max 18核 / 128GB 统存 / 40核 Metal 4<br/>智能网关 127.0.0.1:18080 · Fleet-Ops 编排"]
    end

    subgraph UnitLab ["🏢 单位实验集群 (Unit Lab)"]
        UnitStudio["unit-studio-01<br/>M5 Max 18核 / 64GB 统存<br/>931GB NVMe 高速模型盘 (/Volumes/Model)<br/>目标推理主力候选: Qwen3.8-27B-Splash<br/>当前服务 / 授权 / 生产准入按第六节证据判定"]
        ComputeI9["compute-i9-01<br/>Intel i9-14900HX (24核 / 32线程) / 32GB RAM<br/>430GB NVMe 空闲 · Docker 容器集群<br/>⚡ 编译/测试卸载候选 (i9-run 仅测系统信息)"]
    end

    subgraph HomeLab ["🏠 家庭私域集群 (Home Lab)"]
        HomeStudio["studio-home-01<br/>M5 Max 18核 / 64GB 统存<br/>4.8TB 外置阵列（容量与占用为历史输入）<br/>📚 目标模型归档主库候选 / LM Studio"]
        MiniHome["mini-home-01<br/>M4 Pro 12核 / 24GB 统存（带宽为历史输入）<br/>常驻语义记忆核候选（运行态待复核）<br/>🧠 bge-m3:latest / 出口网关候选"]
        WinY7000P["win-y7000p-01<br/>Intel CPU + NVIDIA RTX 4070 (8GB GDDR6)<br/>CUDA 独占视觉/语音/OCR工坊<br/>👁️ glm-ocr / qwen-image / whisper-v3"]
    end

    subgraph CloudZone ["☁️ 云端边缘"]
        CloudBot["云端中继候选（未绑定资产）<br/>硬件 / OS / 网络 / 授权待核<br/>Webhook / 中继 / 健康仲裁均为目标能力"]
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
| **`unit-studio-01`** | M5 Max (18核) / 64GB 统存 | 1TB 内部 + **931GB NVMe** 外置盘 | 办公 LAN (`192.168.77.112`) / TS (`100.124.50.75`) | 目标代码推理主力候选；Splash 有 Tailnet 基本功能 smoke，生产准入、匿名访问风险与稳定吞吐仍未验收 | **6.8 ms**（历史 LAN 输入；当前边界见第六节） |
| **`studio-home-01`** | M5 Max (18核) / 64GB 统存 | 1TB 内部 + **4.8TB 外置阵列**（容量与占用为历史输入） | 家中 LAN / TS (`100.74.244.58`) | 目标模型归档主库候选、LM Studio；当前权威归属与活跃工件待核 | **29 ms**（历史 P2P 输入） |
| **`mini-home-01`** | M4 Pro (12核) / 24GB 统存（带宽为历史输入） | 512GB 内部 SSD | 家中 LAN / TS (`100.64.110.118`) | 语义记忆向量核与出口网关候选；常驻与当前模型状态待复核 | **28 ms**（历史 P2P 输入） |
| **`compute-i9-01`** | i9-14900HX (**24 核 / 32 线程**) / 32GB | 512GB NVMe (430GB 空闲，历史读数) | 办公 LAN (`192.168.77.109`) / TS (`100.99.19.109`) | CPU 编译/测试候选；`i9-run` 历史探针只读系统信息，真实构建卸载未验收 | **0.8 ms**（历史输入） |
| **`win-y7000p-01`** | Intel CPU + **RTX 4070 (8GB GDDR6)** | 1TB NVMe | 家中 LAN / TS (`100.64.43.36`) | **CUDA 独占视觉/语音/OCR 专用工坊** | **31 ms** (P2P) |
| **云端中继候选（未绑定）** | 未核实 | 未核实 | 未绑定云端实例 | Webhook / 中继 / 健康仲裁为目标能力 | 未核实 |

---

## 三、 模型选型与承载分工候选 (Model Allocation Matrix)

以下矩阵是基于历史测试材料形成的目标分级；对应型号在目标节点的当前可用性、协议兼容性和性能需逐项复核：

```text
[分层规划]
  ├─ Tier 1: 目标 Agent 主力候选 (Qwen3.8-27B-Splash / Swift1.5)  ==> unit-studio-01 (64G NVMe；准入待验)
  ├─ Tier 2: 复杂长上下文工程攻坚 (Qwen3-Coder-Next 27B / 64K)  ==> studio-home-01 & unit-studio-01
  ├─ Tier 3: 离线长考做题王 (Gemma-4-31B-QAT, 困难 4/4)          ==> studio-home-01 (离线异步)
  ├─ Tier 4: 常驻向量记忆引擎目标 (bge-m3:latest；运行态待复核)   ==> mini-home-01
  ├─ Tier 5: 专用 CUDA 视觉/OCR/语音工坊 (glm-ocr, whisper, image) ==> win-y7000p-01 (RTX 4070)
  └─ Tier 6: 24核/32线程 CPU 编译与测试候选（实际卸载待验收）       ==> compute-i9-01
```

### 1. 目标 Agent 主力候选（单位 Mac Studio）
- **核心模型**：`Qwen3.8-27B-Splash` (17.38GB yuzu 4bit + DFlash2 投机解码层 + ANE 预填优化)
- **历史测试材料中的性能**：简单档 **20/20**、困难档 **4/4**（历史 R2）；这些读数未在本轮重跑，也不构成本机当前服务的性能验收。
- **目标缓存**：计划使用 `/Volumes/Model` 作为模型热缓存；磁盘归属、模型独占、运行时驻留和内存压力都须现场验收，不由目录存在推定。

### 2. 复杂工程与长上下文攻坚（双 Studio 互备）
- **候选模型**：`Qwen3-Coder-Next` (27B 5bit / GGUF；65,536 上下文为历史资料中的能力声明，需按实际后端复核)
- **历史测试材料**：曾记录 Responses 与 Messages 协议、Codex CLI 与 Claude Code 测试 4/4；本轮未复核对应模型、服务版本和客户端结果。

### 3. 离线慢工做题王（家庭 Mac Studio 离线专用）
- **核心模型**：`gemma-4-31b-qat` (GGUF Q4_0, 18.85GB)
- **历史测试材料**：曾记录困难档 4/4 和约 17 tok/s；此结论未在本轮重跑，不能直接推出当前部署状态或普遍优越性。

### 4. 常驻向量记忆与语义检索目标（Mac mini M4 Pro 候选）
- **核心模型**：`bge-m3:latest` (Ollama 托管，1024 维 Dense 向量)
- **历史观测**：曾记录跨网热调用约 **120ms** 与 **Swap 0.00MB**；本轮未刷新这些随机器状态变化的读数。
- **目标边界**：规划将 Mac mini 用作语义检索与家庭出口节点；大模型加载限制、稳定常驻和当前资源水位需由设备 owner 确认并现场验收。

### 5. 专用 CUDA 视觉/语音/OCR 专用工坊（Windows Y7000P 独占）
- **核心模型**：`glm-ocr`（高精度表格与文档图结构还原）、`qwen-image-2.1`（高精度绘图与局部编辑）、`whisper-large-v3-turbo`（会议/音视频转写）。
- **历史记分卡读数**：RTX 4070 Laptop (8GB GDDR6)，空闲约 6.8GB 显存、0% 负载；不是当前 GPU 状态，也不能单独证明多模态 API 可用。

### 6. 目标 CPU 编译/集成测试节点（Compute-i9）
- **已登记硬件**：Intel i9-14900HX **24 核 / 32 线程**、32GB RAM；“32”是逻辑线程数，不是物理核心数。430GB 空闲 NVMe 是有时间戳的历史读数，不作当前容量保证。
- **历史探针范围**：`i9-run` 曾以 `uname -r && nproc` 检查远端系统信息；`nproc=32` 返回逻辑处理器数，不证明 32 个物理核或可承载并发。该探针不验证真实工程构建、测试隔离、产物回传或故障恢复。透明卸载仍是目标能力，须经原生派工治理和真实任务验收后才能启用。

---

## 四、 目标存储分级与模型流转管线 (3-Tier Storage & Sync Architecture)

```text
[全域存储层次规划]
Level 1: 实时推理盘 (Local Hot Cache)
  └─ unit-studio-01: /Volumes/Model/models (931GB NVMe；空闲量为历史读数)
     └─ 仅存放当前激活模型与投机草稿权重 (Qwen3.8-27B-Splash, Qwen3-14B)

Level 2: 目标全域模型主库（权威归属与当前载荷待核）
  └─ studio-home-01: /Volumes/SHAREDMODEL/lmstudio（1.9TB、849GB、43 款均为历史登记读数）
     └─ 容纳所有量化级别、GGUF/MLX、投机草稿、多模态权重与原始 checkpoint
  └─ studio-home-01: /Volumes/MOVESPEED (1.9TB, 空闲 1.8TB 备用归档)

Level 3: 目标跨域传输机制（sync-models 接口待验证）
  └─ 目标采用受控跨域传输；WireGuard、rsync/aria2 与 29ms 均为历史设计输入，当前路径未验证
  └─ 摘要校验、链接建立与恢复机制属于待实现/验收能力
```

### 候选同步命令接口（实现与现场验收未证）

以下命令来自历史设计材料，仅说明目标接口；本轮未确认命令是否已安装、可执行或完成源/目标摘要校验。
- **目标查询接口（实现待核）**：`sync-models status`
- **查询目标归档主库模型（当前载荷待核）**：`sync-models warehouse`
- **目标：从家庭归档候选同步至单位 NVMe**：
  ```bash
  sync-models copy-to-unit Qwen3.8-27B-Splash
  ```
- **目标：从单位回流新微调/转换权重至家庭归档候选**：
  ```bash
  sync-models copy-to-home <model_name>
  ```

---

## 五、 目标网络通信与本地模型入口 (Zero-Hop Smart Gateway)

```mermaid
sequenceDiagram
    participant User as 开发者 / 本地 Agent (Claude Code / Codex)
    participant GW as 本地智能网关 (127.0.0.1:18080)
    participant LAN as 单位局域网 (192.168.77.112:8000)
    participant TS as Tailscale P2P (100.124.50.75 / 100.74.244.58)

    Note over User,TS: 目标请求流示意，不代表当前接线或已经验收的回退路径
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

### 历史网关设计输入 (`~/.local/bin/omlx-smart-gateway.py`)

该脚本为异主个人工具，登记为 observe-only；不可据此设计说明修改、重启或扩展它。生产推理路径应接入既有 AetherForge/omlxc 治理链。下表是待裁决的历史设计，不是已生效配置：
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
    全节点联通与实测记分卡归档       :active,  des1, 2026-11-05, 2026-11-06
    section 阶段 1: 推理主力投产
    Qwen3.8-27B-Splash 同步至单位 NVMe :active,  des2, 2026-11-06, 2026-11-06
    Splash 原生投机解码服务启动(:8001)  :done,    des3, 2026-11-06, 2026-11-06
    实测代码回路吞吐与验收               :active,  des4, 2026-11-06, 2026-11-06
    section 阶段 2: 智能网关演进
    受管路由设计与准入梳理           :active,  des5, 2026-11-06, 2026-11-07
    AetherForge/omlxc 生产路由接入     :         des5a, after des5, 1d
    Codex / Claude Code 全量挂载      :         des6, after des5a, 1d
    section 阶段 3: 多模态与重度卸载
    Y7000P CUDA 视觉端点集成接入       :         des7, after des6, 2d
    i9 24核/32线程节点的编译与测试卸载验收（待治理准入） : des8, after des7, 1d
```

### 详细步骤说明
1. **里程碑 1 (部分验证)**：单位 Studio 的两个登记模型目录均实测存在，服务模型清单可读；目录间来源关系、逐文件摘要和历史记分卡所称的同步回执尚未核实，不能据此认定 `sync-models copy-to-unit` 已完成；
2. **里程碑 2 (控制面与基本推理已验，吞吐未验)**：`com.user.splash-server` LaunchAgent 正在运行。17:48 CST 经修复后，`:8001` 仅绑定启动时取得的 Tailnet IPv4；MBP 实测 Tailnet TCP 与 `/v1/models` 可用，单位 LAN TCP 探测未建立；两次未带 `Authorization` 头的短推理请求中，第二次返回 `OK`，第一次以 `finish_reason=length` 截断且无文本。功能 smoke 不构成吞吐、稳定性或其他来源授权策略的验收；
3. **里程碑 3 (未完成)**：现有 `omlx-smart-gateway.py` 仍按全局最低探测延迟选后端。安全收敛后当前选中 oMLX LAN；请求 `model=default` 返回 404，因为该模型 ID 不在 oMLX 清单中。未证明可兼容的双引擎回退，亦未接入 AetherForge/omlxc 的受管路由；
4. **里程碑 4 (未开始)**：`i9-run` 的单次系统探针不能证明任意构建或测试已透明卸载。单位 i9 的生产派工仍须遵照其资产授权和 Workspace 原生准入流程。

### 现场状态复核（2026-11-06 17:10 CST）

本节记录本机 MBP 在 17:10 CST 的现场快照；私有回执为 `phase1-live-verification.json` 与 `phase1-tailnet-bind.json`。17:48 CST 的追加复核位于本节后，更新绑定与推理状态；更早回执曾观测到的通配地址监听不能覆盖后续读数。

| 要求 | 当前证据 | 判定 |
|---|---|---|
| 单位 Studio 身份与服务 | SSH 身份为 `unit-studio-01`；Splash LaunchAgent 有活动 PID，`:8001` 监听实测 Tailnet 地址 `100.124.50.75`；仓内 `config/machine-anchors.json` 仍登记 `100.90.191.45` | 服务运行已验证；机器锚点端点冲突待资产 owner 裁决 |
| 网络边界 | 17:10 快照时服务对实测 Tailnet 地址的模型清单请求返回 200、LAN 地址连接失败，应用级防火墙规则未核实；17:48 补测发现曾有 wildcard 监听，现已修正为 Tailnet-only。两次无 `Authorization` 头的 Tailnet 请求中一次完成推理 | 当前 Tailnet-only 绑定及 LAN/Tailnet 可达性已有实测；成功请求表明该 Tailnet 来源不需要 API key，其他来源授权策略与应用防火墙仍未核实 |
| 模型工件与复制 | 两个登记路径 `~/.local/share/work-agent/models/Qwen3.8-27B-Splash` 与 `/Volumes/Model/models/Qwen3.8-27B-Splash` 均报告存在、目录读数约 16G；未取得源端到目标端的摘要对账 | 两处工件存在，完整复制关系未证 |
| 推理吞吐 | 历史记分卡对比自相矛盾：同步小节记录 `--dry-run`，部署小节则称已复制；记分卡的 97.6–116.6 tok/s 没有附原始测量回执。17:48 完成两次有 token 上限的功能 smoke，但没有运行吞吐基准 | 基本推理 `VERIFIED`；吞吐 `UNVERIFIED` |
| 受管网关路由 | 17:10 CST 快照中本机 `:18080` 选择 `unit-studio-omlx-lan`；传入 `model=default` 后 oMLX 返回 404，说明模型 ID 不兼容，不代表服务不可用，也没有证明故障回退。Claude 配置仍指向 `:3425`；本机 OMLXC 声明有 `unit-studio` 节点，但无对应 backend 或 placement | 默认路由与客户端接入未完成 |
| i9 编译卸载 | 仓内登记是 24 个物理核心／32 个线程，已有历史 `nproc` 探针；未取得真实工程构建或测试卸载回执 | 部分硬件事实已知，执行能力未验收 |

计划中的 `omlx-smart-gateway.py` 是 Workspace 登记为 observe-only 的异主个人工具，不在受管仓库内；Workspace 规定物理落点归 omlxc，活动算力路径归 AetherForge/omlxc。当前 omlxc 主检出有未提交改动，Workspace 原生工作流状态另有活跃锁。本轮没有改该网关、OMLXC 配置或 Agent 客户端设置，也没有绕过这些治理边界。

### 现场追加复核（2026-11-06 17:48 CST）

17:42 CST 的只读检查发现 Splash 启动封装实际传入 `--host 0.0.0.0`，`:8001` 对单位 LAN 的 TCP 连接可达，与上方 17:10 的 Tailnet-only 记录不一致。随后依既有授权，将启动封装改为使用其已计算的 Tailnet IPv4 变量，并保留修前副本；原 `com.user.splash-server` LaunchAgent 重启后 PID `54165` 仅在 Tailnet IPv4 的 `:8001` 监听。复核结果：Tailnet TCP 可达、单位 LAN TCP 探测未建立，Tailnet `/v1/models` 为 HTTP 200。未发送 `Authorization` 头的 `/v1/chat/completions` 进行了两次短请求：首个 8-token 预算请求以 `finish_reason=length` 结束且没有文本；第二个 128-token 预算请求返回 HTTP 200、`finish_reason=stop`、输出 `OK`，耗时约 480 ms。

此处补齐“Tailnet-only 绑定 + 基本推理功能”两项证据，不把短请求视为吞吐或稳定性基准。本次成功请求证明该 Tailnet 来源不需要 API key；其他来源的授权策略与应用防火墙仍未验证。模型权重复制来源、受管网关默认路由和 Agent 客户端接入也未验证。节点脚本与回退副本的身份摘要、LAN/Tailnet 测试及推理回执保存在仓外 `~/.local/state/work-agent/infrastructure-implementation/20261105-phase4/` 的 `0600` 私有记录中。

### 现场只读续核（2026-11-06 23:44 CST）

MBP 经 Tailscale 当前状态将 `unit-studio-01` 解析为在线节点。对该节点依次执行无授权头的只读 GET：`/health` 返回 HTTP 200（约 143 ms），`/v1/models` 返回 HTTP 200（约 95 ms），模型清单列出 `incoai/Qwen3.8-27B-Splash`、`Qwen3.8-27B-Splash`、`default`。本次没有请求 chat completion，也没有检查单位 LAN 或非 Tailnet 来源；所以只确认测量时 Tailnet 路径可读，不代表推理成功、API key 规则、吞吐/稳定性、回退或其他来源的授权状态。脱敏私有回执 `~/.local/state/work-agent/infrastructure-implementation/20261105-phase4/compute/20261106T1543Z-unit-studio-readonly.json`（`0600`）。

### 后续安全与路由准入（2026-11-06）

18:38 CST 再查准入面：Workspace 主检出仍为 `main`、落后其本地 `origin/main` 跟踪引用 40 个提交且有大量既存改动；原生 `agent-workflow.py status --json` 在 Python 3.13 下返回 `ok=false`，仍列出两个 active runs（`20261104T092627Z-project-code-change-356e143c`、`20261104T115230Z-project-code-change-d825f60f`）。OMLXC 子检出为 detached HEAD，9 个产品／测试文件处于未提交修改。故不在该共享子检出上开工，也不绕过原生准入；这只表示本轮准入状态，不对相关 run 的 owner 意图作推断。

18:42 CST 对目标机安装代码与启动链做只读核查：Splash 的 `serve_options.py` 实现 `--api-key`，默认读取 `SPLASH_API_KEY`；`http_security.py` 校验 Bearer 与 `x-api-key`，`server.py` 调用该校验。实际 LaunchAgent 的环境键只有 `HOME`、`PYTHONUNBUFFERED`、`TOKENIZERS_PARALLELISM`，没有该密钥或 `--api-key` 参数；启动封装不引用该环境变量或参数，LaunchAgent 域的同名全局变量也为空。结合前述未带 Authorization 的成功请求，可判定该已核启动路径当前允许匿名推理。封装还设置了 `--allowed-origin '*'`；这不代表可从 Tailnet 外访问，但会扩大任何已有网络路径之浏览器来源的跨域可读面，需在鉴权接入时一起收敛并验证。只读回执 `splash-auth-implementation-20261106.json`（`0600`）保存 plist、封装和服务实现摘要，不含密钥值。Tailnet-only 绑定降低了可达面，不等于应用层鉴权。现有 OMLXC/AetherForge 有 Keychain 凭据引用与非 loopback 网关鉴权合同，但没有发现指向本机 Splash `:8001` 的正式 backend/placement；OMLXC 活配置中的 unit Studio 项仍指向旧 Magpie `:3425` 路由。目标用户 GUI／LaunchAgent 上下文读取 Keychain 的可行性也未验证。

因此下一阶段先在 OMLXC 独立 governed worktree 内完成 backend／placement 与凭据注入方案及合同检查，再按其原生 claim、start、review、release 流程接入；保留现有 Magpie backend，不在 work-agent 复制网关，不把密钥写入 plist、脚本、argv 或日志。当前 OMLXC 检出有未提交改动且 Workspace 存在活跃治理状态，本轮未创建或修改该仓的配置、凭据和客户端路由。Tailnet 来源的匿名访问仍是已知安全缺口，直到受管鉴权接入并分别验证无凭证拒绝、有效凭证成功、健康路由可用及重启后注入持续有效。

### 正式准入续核（2026-11-06 19:37 CST）

通过 Workspace 原生 `agent-workflow.py status --json` 与只读 `observe` 再核：正式状态仍有两个 active run，分别为 `20261104T092627Z-project-code-change-356e143c`（BET-Y2Q4-T10-282，B4b spine ingress/ruler）与 `20261104T115230Z-project-code-change-d825f60f`（BET-Y2Q4-T10-285，Agora daemon health），均与本算力计划中的 OMLXC 路由接入无关；status 返回 `ok=false`。observe 报告 7 个 expired path locks；另逐条指出这两个 active run 均缺 `project.lock.yaml` 与 `root-gate.lock.yaml`。它是只读审计；本轮未清理锁、接管 run 或创建新 claim。故受管路由改动继续不具备原生写入准入，待正式 owner／Broker 解决 run 与锁状态后再申请本任务自己的 claim/start。

20:22 CST 由原生只读 `agent-workflow.py observe --json` 复核，仍为 `ok=false`、`decision=escalate`、405 runs、7 locks；7 个均为 expired path locks，两个 active run 均被标记缺 `project.lock.yaml` 与 `root-gate.lock.yaml`（stale run / lock likely TTL-cleaned）。本次没有读取或推断 owner 意图，也没有修改 Workflow 状态、清锁、接管或创建 claim；准入阻断仍在，后续仍须等原 owner／Broker 处理并重新观测。

20:41 CST 使用 Python 3.15 再跑原生只读 observe，结果未变：`ok=false`、`decision=escalate`、405 runs、7 locks；仍是同两条 stale active run 缺 `project.lock.yaml` 与 `root-gate.lock.yaml`，7 个 expired path locks 名单一致。原生准入继续未满足；没有修改状态、清锁、接管或创建 claim。

同一时间只读复查 launchd fullrefresh：父 PID `31398`、采集子 PID `37245` 仍存活；子进程已运行约 21 分 43 秒，日志尾部仍为 19:15:34 CST `checkout_synced`，没有采集终态或发布事件。此为超过源码注释典型时长但未达到 3600 秒显式 timeout 的运行读数；当前维持 `IN_PROGRESS / UNJUDGEABLE`，没有停止、重启或并发启动。Dashboard 与此运行的因果关系仍未建立。

#### Splash→OMLXC 路由接入验收矩阵（执行前置条件，不代表已实施）

| 验收面 | 必须满足的结果 | 证据与失败边界 |
|---|---|---|
| 原生准入 | 在 OMLXC 隔离 worktree 取得正式 claim/start；确认目标分支与目标文件无人持有冲突锁 | 原生 workflow receipt；不得以本仓文档、临时文件或 detached dirty checkout 替代 |
| 节点与网络授权 | 新增独立 Splash backend，不覆盖现有 Magpie backend；node 的 Tailnet peer ID、公钥、MagicDNS、Tailnet IP、HTTP `8001` 与 `allowed_ssh_users` 完整匹配 | schema-v1 配置校验与 OMLXC Tailscale `authorize_http` 读数；IP/hostname 单独出现不构成授权；`allowed_ssh_users` 是 SSH 用户集合，不等同来源主机／端口规则 |
| Secret 生命周期 | 节点服务与 OMLXC 客户端通过受管 Keychain 引用传递 API key；LaunchAgent 重启后仍能解析，且 plist、脚本、argv、日志均不含明文 | 目标 GUI/LaunchAgent 上下文正反向 Keychain 回执；SSH 中能读 Keychain 不可替代目标启动上下文证明 |
| 服务网络边界 | Splash 仅监听目标 Tailnet 地址；应用层启用原生 key；把 `--allowed-origin '*'` 收敛为已批准的来源 | 记录监听地址与测量时刻；Tailnet 测点成功，并分别记录单位 LAN 和指定非 Tailnet 测点的结果。结论只覆盖实际测试来源，不外推为所有非 Tailnet 均不可达；未获准 origin 的浏览器跨域读取失败。CORS 失败不能代替网络层隔离 |
| 协议与路由 | 使用 OMLXC 现有受支持 adapter/protocol，以真实 `/v1/models` 的模型 ID 建 placement；客户端调用后回执能指出预期 `X-OMLXC-Placement` 与 `X-OMLXC-Backend` | exact model 成功；`model=default` 这类未经服务清单确认的 ID 不作验收；未实现并验收回退前，不宣称双引擎容灾 |
| 鉴权与功能 | 无凭证推理返回拒绝；正确凭证推理成功；无凭证 `/health`、`/ready` 按 Splash 合同可用；至少一次短代码任务返回可判文本 | 分别记录 HTTP 状态、响应终止原因、实际落点及脱敏请求上下文；一次成功不代表吞吐或稳定性 |
| 发布与回退 | 通过 OMLXC plan-only、合同测试、独立 review 与原生 release；失败时只撤新增 Splash backend/placement，保留既有 Magpie 项 | 发布前后配置摘要、release 身份、运行态读数与回退回执；服务 PID、HTTP 200 或配置有效都不能单独代替 acceptance |

---

### 正式准入续核（2026-11-06 23:47 CST）

再次只读执行 Workspace 原生 `agent-workflow status --json` 与 `observe --json`：`status` 返回 `ok=false`、退出码 1，显示 405 条运行、2 条仍标为 active、7 个 stale/expired locks、0 个 live locks；`observe` 为 `decision=escalate`、9 条 findings，其中包括 7 个过期锁。随后过滤回读两条 `active_run_missing_locks` finding，确认两条运行各自同时缺少 `project.lock.yaml` 与 `root-gate.lock.yaml`。Workspace 主检出 `main` 落后本机 `origin/main` 40 个提交且有 28 个原生状态列出的 changed paths；OMLXC 子检出仍是 detached HEAD，8 个既存改动文件。由此受管路由当前不具备可证明的 claim/start 前置条件。

本轮没有清理锁、关闭或接管 active run、创建 claim/start、改 OMLXC 文件或同步 Workspace；0 个 live locks 不会自动解除 active run 与丢失全局锁之间的不一致。私有摘要回执 `~/.local/state/work-agent/infrastructure-implementation/20261105-phase4/compute/20261106T1547Z-workspace-omo-gate-state.json` 与锁细节回执 `~/.local/state/work-agent/infrastructure-implementation/20261105-phase4/compute/20261106T1549Z-active-run-lock-detail.json`（均 `0600`）。待原 owner／Broker 修复或正式收口这两条运行并让 observe 通过后，再从独立 worktree 按受管流程推进 Splash backend、Keychain 注入和路由验收。

### Splash adapter 契约核对（2026-11-06 23:54 CST）

对现有 OMLXC 源码作只读检查，发现“复用现有 OpenAI-compatible adapter”尚无证据成立：`LmStudioAdapter` 的推理端使用 `/v1/chat/completions`，但发现/库存路径还读取 LM Studio 专有 `/api/v1/models`；该 adapter 构造路径没有接收 `BackendConfig.credential_ref`，目前 composition 只把该 Keychain 引用传给 `OmlxAppAdapter`。而 `OmlxAppAdapter` 在探测前强制要求 `/api/status` 返回受支持的 oMLX 版本，并以 `/v1/models/status` 读取运行状态。现有 Splash 现场证据只覆盖 `/health`、`/v1/models` 及短推理，不证明它实现 LM Studio 原生目录面或 oMLX 状态/版本面。因此不能把现有两种 adapter 中任一个视为已兼容。

本结论基于当前 OMLXC detached dirty checkout 的代码读数；`src/omlxc/adapters/lmstudio.py` 等文件本身有既存未提交改动，未对其作修改。下一次受管实现应先由 OMLXC owner 明确选择：增加通用 OpenAI-compatible adapter（只要求已验证的模型目录与 chat 合同、Keychain 鉴权）或为 Splash 建受约束的专用 adapter；不得借用 LM Studio 原生管理接口假装协议一致。需要合同测试证明 `/v1/models` 认证、模型 ID 精确匹配、chat/stream 与错误语义，并证明 adapter 不调用 Splash 未提供的管理端点。之后才可继续 backend/placement 配置和原生发布验收。此发现不解除上文 Workspace 原生 claim/start 阻断；没有创建 worktree、写 OMLXC 或探测凭据。

### 现场只读续核（2026-11-07 01:55 CST）

MBP 对本机 `http://127.0.0.1:8000/v1/models` 做一次 GET，HTTP 200，返回 11 个模型 ID；仅记条目数，未留模型名、发推理请求或调用加载接口。该响应只证明测量时清单 API 可读，不证明模型权重已就绪或真实推理可用。

同一时点只读检查指定卷路径：`/Volumes/Model` 不存在；`/Volumes/MODEL-STORE` 是已挂载目录，文件系统容量约 1907.53 GiB、可用约 1907.25 GiB。`diskutil info` 对两路径均因 DiskManagement framework 不可用而退出 1，未读到卷 UUID 或物理设备身份。因此不能把 MODEL-STORE 认作计划中的模型盘；旧 `/Volumes/Model` 权重链接、复制关系与模型存储主库仍未验收。没有枚举卷内容、读取模型文件、访问远端或改变本机配置。

本次脱敏回执 `.omo/evidence/c02-mbp-compute-readonly-20261106T175536Z.json`（`0600`）。此读数不解除本阶段关于实际推理、跨节点路由、存储身份与多引擎回退的验收缺口。

## 七、 运维守卫与防崩溃规程 (Guardrails & Observability)

1. **Swap 看门狗规范（杜绝历史 15.6GB Swap 重演）**：
   - 守护脚本每 60 秒轮询各节点 `vm.swapusage`；
   - 阈值设定：Mac mini 连续两次监测到 Swap > 512MB 即触发告警；Mac Studio Swap > 4GB 自动阻断新任务并清理悬挂缓存。
2. **全域监控大屏联动**：
   - 依托 `~/Project/fleet-ops/tools/collect.py` 定时巡检全网 23 个资产点；
   - 状态写入 `state.json`，在 Mac 菜单栏 SwiftBar 呈现两地 Studio、Mini、i9 与 Y7000P 的实时时延、核心负载与显存使用。
3. **安全与网络隔离红线**：
   - 严禁通过外网明文暴露 `:8000` / `:1234` / `:11434` 端口；链路限制在 WireGuard/Tailscale 网络，应用层 API 鉴权须另行配置并独立验收。

---
*编纂责任人：架构治理团队 (Antigravity Global Compute Fabric)*  
*版本：v2.0 终版规划方案*
