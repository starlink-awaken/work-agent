# 本地算力全链路架构与战略（2026-10-28）

> 定位：基于 2026-10-23 ~ 10-28 实测盘点的**现状全景 + 问题清单 + 目标架构 + 分阶段路线**。
> 范围：omlxc/omlx、aetherforge、LM Studio、ollama（本地/家庭）、8+3 台机器、magpie、SwiftBar、ops 引擎。
> 所有现状描述均为实测读数，标注 `[实测]`；推断与规划标注 `[设计]`。

---

## 一、机器矩阵与角色现状 `[实测]`

```
┌─ 单位机房 ──────────────────────────────────────────────┐
│ UM870 (exec-host-01, PVE)                                │
│  ├─ VM 101 vm-code-01   ── 实验 LAN 77.11                │
│  ├─ VM 102 vm-browser-01 ── 实验 LAN 77.12               │
│  ├─ sdb 13T backup-hdd（备份纵深池，22:00 vzdump ×10代）  │
│  ├─ sda 13T hdd-data（冷数据 NFS 层）                     │
│  └─ NVMe 400G backup-staging（21:00 vzdump 近 3 代）      │
│ bot-01 (77.21) i5-2415M  状态与通知                       │
│ bot-02 (77.22) i5-2520M  材料预处理                       │
│ bot-03 (77.23) i5-2520M  公开采集（试点，/opt/lb-worker） │
│ bot-04 (77.24) i5-2520M  可信测试（/opt/lb-worker）       │
│ bot-05 (77.25) i5-2520M  PBS 备份宿主（infra，:8007）     │
│ bot-06 (77.26) i5-3210M  ★新·扩展池（WoL-S3 已验证）      │
│ bot-07 (77.27) i5-3210M  ★新·扩展池（已装机验收）         │
│ bot-08 (77.28) i5-3210M  ★新·扩展池（已装机验收）         │
│ CPE-S01 随身WiFi (77.1)  蜂窝出口【下行故障 0.00Mbps】    │
└──────────────────────────────────────────────────────────┘
┌─ 家里 ──────────────────────────────────────────────────┐
│ mac-mini-brew (100.64.110.118, Apple Silicon)            │
│  └─ ollama :11434  qwen3-embedding:8b / bge-m3 /         │
│     gpt-oss:20b / gemma4:31b-mlx【v6 公网可达】           │
│ mac-studio (100.74.244.58, Apple Silicon)                │
│ xia-y7000p (100.64.43.36, Windows 游戏本)                │
│  └─ 联想拯救者 Y7000P：fleet+home 中唯一 NVIDIA dGPU 设备 │
│     【算力角色待盘点——见 §3.1 注】                        │
└──────────────────────────────────────────────────────────┘
┌─ MBP（办公桌，128G 统一内存）────────────────────────────┐
│ 推理引擎 ×4 并存：                                        │
│  LM Studio（31 模型/507G，19B GGUF Metal 常驻）           │
│  omlx-server :8000（10 模型 17.8G 常驻，全模态）          │
│  ollama :11434（3 模型）                                  │
│  omlxcd 路由（21 模型路由表）+ omlx-ensure-loop 守卫      │
│ 网关组件：aetherforge 网关（运行中，governance SSOT）     │
│ 管理面：magpie 启动器 / SwiftBar ×3 / ops 引擎 v0.3      │
└──────────────────────────────────────────────────────────┘
```

**温区对照** `[实测 10-29]`：2011/2012 批空载 67–77°C（工作日时段），bot-06 新机 55°C，
UM870 53.8°C。bot-23 曾冲 81°C（已限频 1.6GHz 止血，待清灰根治）。

## 二、推理引擎与模型现状 `[实测]`

### 2.1 MBP 四引擎并存（计算面）

| 引擎 | 端口 | 常驻内存 | 模型数 | 当前状态 |
|---|---|---|---|---|
| LM Studio/llama-server | 49473（内部） | 21.4G | 31 个/507G，**19B GGUF 已加载** | Metal GPU 活跃推理中 |
| omlx-server | 8000 | 17.8G | 10 个已加载（chat/vision/asr/tts/rerank/embedding 全模态） | 常驻 |
| ollama | 11434 | ~1G | embeddinggemma / muse-glim:30b / gemma4:31b-mlx | 常驻 |
| omlxcd（路由，无推理） | — | — | 21 模型路由表 | 由 omlx-ensure-loop 守卫 |

### 2.2 路由表（omlxcd 21 模型 `[实测]`）

| role | 数量 | 引擎分布 |
|---|---|---|
| chat | 9 | lm_studio×6 / mlx_lm×2 / llama_cpp+ollama |
| vision | 8 | lm_studio×6 / mlx_vlm×2 |
| rerank | 2 | lm_studio / mlx_embeddings |
| embedding | 2 | mlx_embeddings（**8G "embedding" + 1G embed-bge-m3**） |

### 2.3 关键缺陷 `[实测]`

**E1 · omlx 向量端点死亡**：`embedding`/`embed-bge-m3` 声明为 `mlx_embeddings` 引擎，
前置 `pip install mlx-embeddings` **未安装** → `/v1/embeddings` 配置存在、实际不可用。
对照：RAG 栈（kos 知识库）的 embedding 依赖因此悬空。

**E2 · 家里 mac-mini 已有现成替代且更强**：ollama 内 **bge-m3:latest（1.2G）实测返回 1024 维向量、
暖机 0.49s/次** + qwen3-embedding:8b（升级选项）。tailnet 直连路径存在（magpie/omlxcd 均已在用）。

**E3 · MBP 在单位时的中继瓶颈**：单位网 = 对称 NAT + 无 v6 + 无端口映射（实测），
到家里三台全落 DERP bjc 中继 16-19ms（自建 bj-aly 阿里云北京，双端同城已是最优位置）；
**中继吞吐天花板 = bj-aly 带宽规格**（当前轻量 2C/1.7G）。

**E4 · 蜂窝出口绕行江苏**：CPE 的 ESIM 为江苏发卡，蜂窝数据锚定江苏核心网
（出口 IP 实测 117.61.25.225/194.45/53.220 三变 = 江苏电信池），
RTT 代价 +22ms（29.7ms vs 单位宽带 7.4ms，同目标实测）。

**E5 · 推理并发争用**：LM Studio 19B 推理（GPU 74%）+ magpie/omlxcd 的 ollama 调用并发时，
统一内存带宽打满 → load 25-33 → 全系统卡（MBP 实测，四引擎共享 Apple 统一内存无隔离）。

**E6 · ops 引擎模型层观测为零**：collectors 无任何 model/llm/ollama/GPU 采集——
SwiftBar 看不到模型池状态，engine 告警不覆盖推理层。

**E7 · CPE 下行硬件级故障**：双运营商 attachment 同症状（上 13.4M ✓ / 下 0.00 ✗）、
重启无效、信号已优化至 -84dBm 仍 0 → 排除套餐/信号/运营商，**硬件/固件嫌疑，走售后**。

## 三、目标架构（T 系）

### 3.1 推理分层原则 `[设计]`

```
┌────────────────────────────────────────────────────────┐
│ L1 重对话/长文生成（19B-45B）                           │
│    → LM Studio/Metal（MBP 在桌时）                      │
│    → mac-mini ollama（MBP 离家时，tailnet 直连@家）      │
├────────────────────────────────────────────────────────┤
│ L2 嵌入/Rerank（高频小请求，RAG 生命线）                 │
│    → mac-mini ollama（bge-m3 / qwen3-embedding 常驻）    │
│    → tailnet 15-30ms 固定开销，embedding 单发 0.5s       │
│    → MBP 侧 omlx embedding 端点废弃（E1，不修）          │
├────────────────────────────────────────────────────────┤
│ L3 多模态（vision/asr/tts）                              │
│    → omlx-server（MBP 本地，全模态常驻优势保留）          │
├────────────────────────────────────────────────────────┤
│ Fleet 8+3 台                                            │
│    → 纯任务执行，不做推理（无 GPU、i5 撑不动）            │
│    → 例外：bot-06 定位【备份恢复验证机】                  │
└────────────────────────────────────────────────────────┘
```

**理由**：embedding/rerank 是 RAG 高频生命线，但单请求轻（毫秒级计算）——
放家里 mac-mini（常开、有 v6、模型已就位）比放 MBP（与 19B 推理争抢内存带宽，E5）更稳；
L1 重推理跟着 MBP 的在场状态走：在家直连本地，离家 tailnet 打到 mac-mini 的 ollama。

### 3.2 路由与升级链 `[设计]`

```
magpie / 各 Agent
   │
   ▼
aetherforge 网关（逻辑模型网关，意图→模型决策）
   │
   ▼
omlxcd 路由（21 模型路由表：id→engine 映射）
   │
   ├─ lm_studio → MBP Metal（L1，在桌时）
   ├─ ollama(本地) → MBP L3
   ├─ ollama(mac-mini) → 家里 L1/L2【新增，tailnet】
   ├─ mlx_lm/vlm → omlx-server（L1/L3）
   └─ 失败升级链：lm_studio → ollama(mac-mini) → ollama(本地)
```

### 3.3 出口矩阵 `[设计]`

| 场景 | 出口 | 备注 |
|---|---|---|
| MBP 工作流量 | 单位宽带（en11，7.4ms） | 默认 |
| Fleet 外网（apt/拉取） | CPE 蜂窝【修复后】 | 1.3Mbps@限速档，够 apt |
| Fleet 外网（CPE 修复前） | 临时恢复 MBP NAT（装窗口期） | 用完即撤 |
| Tailscale 打洞 | 家里 v6/UPnP 直连（在家）/ DERP bjc（在单位） | 已按此运转 |

## 四、与 magpie / SwiftBar / ops 的集成设计 `[设计]`

### 4.1 magpie（推理调用方）

- 保持现有 ollama 调用路径不变；**新增 mac-mini endpoint**（`100.64.110.118:11434` 已实测连通）
- embedding 类请求统一指向 mac-mini `bge-m3`（与 RAG 向量空间一致）
- magpie 的 LLM 任务与 LM Studio 19B 推理**错峰**（E5：统一内存带宽无隔离，并发 = 全系统卡）

### 4.2 SwiftBar（菜单观测面）

新增第四插件 **`modelpool.5m.sh`**（模型池观测，补 E6 缺口）：

```
菜单栏：🧠 19B ● | emb ⚠ | GPU 74%
  ├─ LM Studio: 19B 已加载 · GPU 74% · 内存 21.4G
  ├─ omlx-server: 10 模型 · embed ✗(缺前置)
  ├─ ollama 本地: 3 模型 · ollama(mac-mini): 4 模型
  ├─ Tailscale: mini 直连 12ms · studio DERP 16ms · y7000p DERP 17ms
  └─ 点击 → 完整面板（路由表命中/失败计数、各引擎健康）
```

数据源：复用本报告同款采集逻辑（`lms ps`、`/v1/models`、`/api/tags`、`tailscale status`），
5 分钟一刷与 ops 引擎同周期。

### 4.3 ops 引擎（告警面）

**新增 model-pool 采集器**（`collectors/model_pool.py`），纳入现有 5 分钟周期：

| 指标 | 阈值 | 动作 |
|---|---|---|
| omlx /v1/embeddings 可用性 | 探测失败 → CRIT | Bark 通知（E1 缺口直接可见） |
| 各引擎进程存活 | llama-server/omlx-server/ollama 任一消失 → CRIT | Bark 通知 |
| GPU 利用率 >90% 持续 10min | WARN | 菜单栏标记（并发争用可见化，E5） |
| 全舰队最高温 >85°C | WARN | 现有热告警链复用 |
| bot-06/07/08 掉线 | 与现有 bot 掉线告警同链 | 已纳管自动覆盖 |

（模型池采集器为**纯只读探测**，不与推理争抢资源；探测频率 5 分钟一次，单次开销 <100ms。）

## 五、分阶段路线

| 阶段 | 内容 | 依赖 | 产出 |
|---|---|---|---|
| **P0 止血**（已完成） | bot-23 限频止血；CPE 重启排障；seed/ISO/文档就绪 | — | 11/11 在线 |
| **P1 embedding 切换** | RAG embedding 端点 → mac-mini bge-m3（方案：kos 知识库配置切 URL）；omlx 侧 `pip install mlx-embeddings` 作为本地备份 | RAG 配置文件定位 | 向量服务从"死"变"双活" |
| **P2 双备份作业** | ✅ 已完成（21:00 staging + 22:00 hdd 双作业投运） | — | 三点备份 |
| **P3 新 bot 角色分配** | 按用户拍板：备份恢复验证 / 采集扩容 / 机动替补；对应 worker 部署 | 用户定角色 | 8 worker 池 |
| **P4 modelpool 观测** | SwiftBar 第四插件 + ops 采集器上线 | P1 完成（有稳定对象可观测） | E6 缺口关闭 |
| **P5 中继吞吐** | bj-aly 带宽升配评估（轻量云升配或换 spec） | 预算确认 | DERP 吞吐天花板提升 |
| **P6 bot-07/08 装机** | U 盘已就绪，逐台装 + 验收 + 注册 | 硬件在手 | fleet 11/11 |

## 六、已定案与已否决（防回潮）

| 结论 | 依据 |
|---|---|
| FSWJW WiFi 不作实验网入口 | traceroute 实证流量穿单位内网（17.254→10.x），红线不合格 |
| Apple mini S5 魔术包开机不可用 | bot-06 武装态实测失败；Apple 固件无开关；S3 挂起唤醒替代（已验证） |
| 蜂窝 v6"直连"不作 MBP↔家路径 | 实测 1883ms（江苏锚点绕行 + 限速），DERP 16ms 快 100 倍 |
| 定向路由把 Tailscale 赶到蜂窝 | 实测 DERP 16→50ms 劣化，已撤；单位默认路由保持 |
| omlx embedding 端点不修（mlx-embeddings 不装） | mac-mini bge-m3 同款模型家族已服务且更稳；双活待 CPE 恢复后评估 |
| bot-07/08 装机用现有 U 盘（13.2 安装器） | 离线安装可用；13.7 差异由装后 unattended-upgrades 补（CPE 修复后）——若要直接装 13.7 需重做 U 盘（13.7 ISO 已备好） |

---

## 附：本轮全部实测证据索引

| # | 证据 | 数据 |
|---|---|---|
| 1 | 引擎快照 | 11/11 在线，最高 77°C（10-29 09:11） |
| 2 | bot-06/07/08 验收 | SSH 密钥 ✓、Debian 13.7.0/trixie、4C/15Gi/207-221G、machine-id 已录 |
| 3 | mac-mini ollama embedding 实测 | bge-m3 返回 1024 维、暖机 0.49s |
| 4 | mlx-embeddings 未装 | `pip show` 无 → omlx /v1/embeddings 不可用 |
| 5 | CPE 下行故障 | 双 carrier 上 13.4M ✓ / 下 0.00 ✗，重启无效，信号已优化 -84dBm |
| 6 | 蜂窝绕行 | 出口 IP 归属江苏南京 Chinanet（ip-api 实查），RTT +22ms |
| 7 | FSWJW 红线 | WiFi 侧 ping 通 17.254 + traceroute 首跳 17.254 → 10.x 单位内网 |
| 8 | DERP 中继吞吐 | scp 50MB = 2.7Mbps（150s），单位↔家大文件传输瓶颈实测 |
| 9 | 蜂窝 v6 现状 | CPE LAN 下发 240e::/64（MBP/VM 实测有址），原生 ping6 No route to host（NAT64/DNS64 环境证实） |
