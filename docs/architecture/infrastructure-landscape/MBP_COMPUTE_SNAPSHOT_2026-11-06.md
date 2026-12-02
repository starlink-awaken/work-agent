# MBP 算力与本地服务阶段快照

测量时间：2026-11-06 22:51:49（Asia/Shanghai）  
证据回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T145149Z-b80f783c798b.json`  
范围：当前 MBP 上可直接读取的本地模型 API、模型存储路径、Tailscale 客户端、SSH 用户解析与 Dashboard 端点。22:51 基线为只读；后续带时间戳的追核另记录一次可回滚的本地 Tailscale CLI 包装器修复和两次 loopback 推理请求。未连接其他机器，未重启或重配 Tailscale daemon，未调用模型加载/卸载/基准接口。

## 读数

| 面 | 读数 | 可以得出的结论 | 不可据此得出的结论 |
|---|---|---|---|
| 本地模型 API | `127.0.0.1:8000/v1/models` 未带认证请求返回 HTTP 200，列出 12 个模型 ID | 本机 API 在测量时响应，能列出这些 ID | 模型权重已就绪、推理可成功、服务可从局域网或远端访问 |
| 指定模型目录 | `/Users/xiamingxing/.local/share/work-agent/models`、`/Volumes/Model`、`/Volumes/Model/models/Qwen3.8-27B-Splash` 均不存在；`/Volumes/MODEL-STORE` 存在 | 三个指定路径在测量时缺失；另一个指定卷目录存在 | 所有模型文件缺失、`MODEL-STORE` 已挂载预期数据或模型 API 依赖其中某个路径 |
| Tailscale | CLI 报本地 daemon API socket `/var/run/tailscale.brew.sock` 不存在；错误信息称 tailscaled PID 32528 | 本地控制 API 此刻不可用 | Tailnet 断开、进程实际健康状态或远端节点可达性 |
| SSH 身份解析 | UID 501 无 passwd 项；`ssh -G studio-ts` 以 255 退出并报 `No user exists for uid 501`；未发起网络连接 | 当前环境无法完成该 SSH 别名的本地配置求值 | 远端机器离线或网络不通 |
| Dashboard 端点 | `127.0.0.1:43191` 连接被拒绝；指针引用 revision `7f86df5f…`，清单和三个产物摘要匹配；投影生成于 21:00:32，`fresh_until` 为 21:10:32，测量时已过期约 1 小时 41 分；物化 Agent Brief 仍引用旧 revision `000ebf533226…` | 快照时本地端点不可连接，按 `fresh_until` 判定投影租约已过期，物化副本与当前指针版本不同 | launchd 当前具体状态、服务故障原因、旧副本是否被消费者使用 |

监听器筛选读数有两个本地 LISTEN 进程：`python3.1`（PID 5278）与 `magpie`（PID 11756）。回执将其保留为进程/监听筛选结果，没有把它们分别等同于模型服务或具体中心。

## 阶段判断

1. **本机模型目录 API：部分可见。** API 清单可读取，但需要另行验证代表性模型的真实推理、延迟与错误语义，才能将它纳入可承诺的算力服务。
2. **跨节点算力池：尚不可验收。** 本次没有远程连接；Tailscale API 和 SSH 本地身份解析均阻断了这条观测路径。现有配置清单只能用于规划，不能代表节点在线或可调度。
3. **Dashboard 服务：快照时不可用且投影陈旧。** 现有证据没有锁定 launchd 状态和故障原因，因此不执行重启、kickstart 或配置修复；这些动作需在身份解析和控制面证据恢复后单独处理。
4. **下一阶段优先级：** 先恢复并验证 MBP 的本地用户/SSH 求值与 Tailscale 本地控制 API；随后以只读方式重新核对 Dashboard 进程、launchd 与端口；最后在授权和安全边界明确后，为本地模型 API 设计最小真实推理验收。不要据本快照建立新的调度器或搬迁模型。

## 可复核边界

- 原始机读结果和错误文本保存在上述私有回执中，不把主机名、用户路径以外的敏感凭据或令牌复制进仓库。
- 模型 ID 是 API 返回的名称，不是权重清单；未读取模型权重内容，也未发起推理请求。
- `MODEL-STORE` 只记录目录存在及元数据，未递归扫描或哈希其内容。
- 这些都是 2026-11-06 单一时间点的 MBP 读数，不能代表 Mac mini、Studio、单位实验网或云端现状。
- 本记录不修改中心分类、权威登记或部署契约；它为算力中心提供一份有范围的观测输入。

## 22:56 CST 追核：Tailscale 包装器 socket 漂移

在上述基线测量后，对 CLI 连接路径做了只读复核。Homebrew 二进制 `/opt/homebrew/bin/tailscale status --json` 返回成功，状态摘要为本机 `mbp`、backend `Running`、9 个 peer 条目；没有展开或保存 peer 信息。本地包装器 `~/.local/bin/tailscale` 默认指向 `/var/run/tailscale.brew.sock`，该 socket 不存在，所以默认调用失败。通过环境变量 `TAILSCALE_SOCKET=/var/run/tailscaled.socket` 指向当时存在的系统 socket 后，同一包装器返回 backend `Running`。这将前述“Tailscale 本地 API 不可用”修正为**包装器默认 socket 配置漂移**；不能据此说 Tailnet 不通，也未测试任何远端节点。

同次复核中，Python UID 501 用户查找仍失败，`dscl` 用户记录读取失败，`ssh -G studio-ts` 仍在本地配置求值阶段以 255 退出。两类问题目前没有证据证明存在因果关系。未修改用户目录服务、包装器、Tailscale daemon 或 SSH 配置。更新后的脱敏回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T145634Z-tailscale-socket-recheck.json`。

当时下一步应分别处理：确认 Tailscale 包装器预期 socket 并修正文档/包装器默认值；另行恢复 UID 501 的本地目录服务解析后，再验证 SSH alias 求值。随后仅完成了下述可回滚的包装器修复；目录服务和 SSH 身份解析仍未修复。

## 22:58 CST 追核：修复 Tailscale 包装器默认 socket

在保留原文件副本后，将 `~/.local/bin/tailscale` 中唯一的默认值从 `/var/run/tailscale.brew.sock` 改为实测存在的 `/var/run/tailscaled.socket`。没有改变包装器其他逻辑，没有重启或重配 Tailscale daemon。修复后以默认命令 `~/.local/bin/tailscale status --json` 实测返回成功，backend 为 `Running`，自机为 `mbp`，9 个 peer 条目；未展开 peer 信息，也未连接远端节点。

- 回滚副本：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/wrapper-backups/tailscale-wrapper-20261106T145741Z.sh`（原文件 SHA-256 `d6350fc13a9d42c9d5d284b71e8effb62bde09e64aefbd1657b7abd2d4b3231e`）。
- 修复后验证回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T145851Z-tailscale-wrapper-final-verification.json`（私有 `0600`，含最终包装器摘要）。
- 修复后的包装器仅在本机默认 socket 读数上验收；22:56 的前次追核显示目录服务 UID 解析失败、`ssh -G studio-ts` 返回 255。本轮修复后没有重测 SSH。

## 23:00 CST 追核：SSH 身份解析仍受执行环境阻断

只读复测中，`pwd.getpwuid(501)` 仍返回 `KeyError`；`dscl .` 返回 `eServerError`，`launchctl print system/com.apple.opendirectoryd` 返回 `141: Reentrancy avoided`。当前执行用户对本地目录记录文件的 `stat` 返回 `PermissionError`，因此该账户记录究竟缺失还是只是对此执行环境不可读，**不可判**。给 SSH 显式指定用户名、忽略 SSH 配置、设置 `HOME`/`USER`/`LOGNAME` 后再做 `ssh -G`，三种方式都仍报 `No user exists for uid 501`。所有调用均止于配置求值，没有发起网络连接。

脱敏回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T150029Z-user-resolution-readonly.json`（私有 `0600`）。这说明当前自动化执行环境没有足够的目录服务可见性来修复或证明 SSH 身份；没有重启目录服务、改账户记录或尝试权限绕过。下一步需要在正常登录的 macOS 会话中由设备管理员恢复/确认目录服务与账户记录，再用 `ssh -G studio-ts` 复验；在此之前不进行 SSH、远端部署或跨节点调度。

## 23:04 CST 追核：模型目录不等于推理可用

本机 loopback OpenAPI 确认存在 `/v1/chat/completions`。随后各做了一次最多生成 8 tokens 的本地短请求：

| 模型 | 请求结果 | 能得出的结论 |
|---|---|---|
| `gemma-4-e2b-it-mlx-8bit` | HTTP 404，约 9 ms；错误称模型不存在，并列出一组可用模型，其中没有此 ID | 虽然 22:51 的 `/v1/models` 曾列出它，推理面不接受该 ID |
| `chaoliangUNSW--Jev-Style-Qwen3.5-2B-Decision-v2-MLX-bf16` | HTTP 500，约 1.986 s；只返回通用内部错误 | 请求未获成功响应；无法从该错误判断是权重、后端还是请求处理故障 |

23:04 后再次 GET `/v1/models` 返回 HTTP 200，但列表已是 11 个 ID，Gemma 不再出现。它与 22:51 的 12 项列表不同；变化发生时间及是否与两次请求有关都不可判。后续没有再发推理请求，也没有调用管理、基准、模型加载或卸载接口。上述结果否定了“模型清单可读即可代表算力中心可用”的假设；本次抽测的两个模型均未通过推理验收。

本次回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T150454Z-local-model-api-smoke.json`（私有 `0600`）。随后只读摘要扫描了 `~/Library/Logs/oMLX/manual-server.log`：日志 23:03:18 有与 Gemma 404 同时段的 server WARNING；23:03:40 同一时刻出现 scheduler 与 server ERROR，与通用 500 请求在同一时间窗口。脱敏扫描没有识别出异常类标记，也没有建立 500 的根因。原始日志可能包含请求内容，因此没有复制日志行或提示词；摘要回执分别为 `~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T150827Z-omlx-log-summary.json` 和 `~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T151000Z-omlx-scheduler-error-summary.json`（均私有 `0600`）。在原因定位前，不将该 API 作为已验收推理服务，也不接入跨节点调度。

## 23:11 CST 追核：推理目录、状态清单不一致

只读检查 oMLX OpenAPI 确认 chat completion 的必填字段为 `model`、`messages`，schema 识别 `temperature`、`max_tokens` 字段；本次请求最多要求生成 8 tokens。私有回执未保存请求体，故不能逐项确认本次请求是否符合公开契约；即使符合，也不能证明底层模型已正确注册或能完成推理。

紧接着读取 `/v1/models/status`：它返回 12 条记录、`loaded_count=2`，其中前述 2B 模型标记 `loaded=true`，但该模型本轮请求仍返回 HTTP 500。相同测量时刻的 `/v1/models` 返回 11 个 ID；状态清单中有 `Qwen3.5-4B-UD-Q4_K_XL`，而 `/v1/models` 没列它；Gemma 在两个当前清单中均不再出现，这与先前 404 响应未列出 Gemma 一致。为何各接口背后的模型集合不同，仍不可判。只读回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T151152Z-model-registry-reconciliation.json`（私有 `0600`）。没有调用任何改变模型加载状态的接口。

23:14 CST 再次只读对账时，两个端点仍分别返回 11 个 ID 与 12 条状态记录。2B 模型仍报告 `loaded=true`，其登记路径的 `stat` 成功且为目录；`mythos-fast` 也报告 `loaded=true`，但它登记路径的 `stat` 返回 `FileNotFoundError`（只说明该路径查找失败，不证明内存中没有权重）；`Qwen3.5-4B-UD-Q4_K_XL` 的路径是可读目录，但状态为未加载且没有出现在 `/v1/models`。这些矛盾需要针对注册表与运行状态继续调查，不能据单一字段判断服务可用。脱敏回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T151419Z-model-runtime-path-reconciliation.json`（私有 `0600`）。未读取或复制模型路径、目录内容。

## 23:23 CST 追核：模型软链目标路径缺失

从 `~/.omlx/settings.json` 读取到 `model_dir` 与 `model_dirs` 均指向同一个现存目录：`~/.local/share/omlxc/releases/v3.0.14/app-models`；它当前包含 Gemma、Mythos、Coding-Next 等模型入口。逐项只检查软链元数据，Gemma、Mythos、Coding-Next 的链接目标均落在 `/Volumes/Model/LMStudio/...`，但目标查找返回 `FileNotFoundError`。`~/omlx/models-active` 中 Gemma、Mythos 和 Coding-Next 对应的活动投影也指向相同缺失目标。由此可确认这些特定模型链接失效，但不能据此断言其他路径没有副本或已驻留内存不可用。

`/Volumes/MODEL-STORE` 路径对应的文件系统总量约 1.9 TiB、已用约 293 MiB；该目录一级只有 4 项。其一个子目录中可见凭据命名的文件，因此停止深入列举，没有打开或复制其内容。没有证据证明它是缺失的 `/Volumes/Model` 的替代卷。`diskutil info/list` 无法使用 DiskManagement framework，故本轮未能确认该路径对应卷的物理设备身份。私有脱敏回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T152305Z-model-source-path-audit.json` 与 `~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T152413Z-volume-identity-check.json`（均 `0600`）。

补查 `.omlxc-managed.json` 的登记与当前 API 名单：该清单标注更新时间为 2026-09-26，登记 11 个模型名；当前 `/v1/models` 也返回 11 个，但集合不同。清单有而 API 没有的是 Gemma 与 `tts-chatterbox`；API 多出的则是 2B Chaoliang 模型与 `qwen-3.6-35b`。清单只证明管理名单，不证明对应文件存在或推理可用。脱敏差集回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T152824Z-managed-api-model-diff.json`（私有 `0600`）。

再按这四个 ID 对照管理目录入口与状态 API：Gemma 有 app-models 软链但目标路径查找失败；`tts-chatterbox` 在清单中却没有目录入口；2B Chaoliang 没有 app-models 入口，但状态 API 从 Hugging Face 缓存路径登记且标记已加载；`qwen-3.6-35b` 有可解析的 app-models 软链，状态则标记未加载。管理清单、软链入口、运行状态、公开模型列表是四种不同证据，不能合并为一个“可用”标志。只读差集回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T152929Z-model-name-source-reconciliation.json`（私有 `0600`）。

目前最直接的处理路径是先在正常 macOS 会话中确认预期模型盘是否连接并挂载，再以资产 UUID/容量核对其身份；未确认前不把 `MODEL-STORE` 改挂为 `/Volumes/Model`，也不重建模型软链。

## 23:33 CST 追核：只读存储依赖探针

直接调用仓内 `model_gateway_probe.probe_storage()`，超时上限 120 秒；没有运行整套网关审计。探针读取了 App 模型根及其 11 个条目、仓库模型软链农场、卷根/卷身份和文件系统检查日志。此次探针完成用时约 0.65 秒，模型根可读；11 个条目的探针分桶结果均落在 `host`，这只表示路径没有匹配本次识别到的卷根，不构成物理盘归属证明。`/Volumes/Model` 没有出现在可识别卷根中，前述 10 个 App 模型链接仍报告目标缺失，农场为 30/30 链接断链。摘要裁决为 `DEGRADED`，主要由模型投影/农场断链触发。

这次结果不能解释为“已证明 `/Volumes/Model` 未挂载”或“已证明 TCC 阻断”：探针没有取得可识别的该卷身份，旧权重链接目标不可解析；两种原因在现有证据下仍无法区分。文件检查日志读取成功，但没有把日志原文留存或据其推断该卷健康。`/Volumes/MODEL-STORE` 的卷身份同样未读出，未对其内容做任何访问。脱敏摘要回执：`~/.local/state/work-agent/infrastructure-implementation/20261106-hw-p0/compute-snapshot/20261106T1533Z-storage-dependency-summary.json`（私有 `0600`）。

后续应在正常交互式 macOS 会话中确认预期卷是否已连接/挂载，并以 Disk Utility 或 `diskutil info` 的卷 UUID、容量和物理设备身份对照资产记录；确认之前不改挂载点、卷名、软链或模型目录。

## 2026-11-07 追记：主机用户上下文限制

后续在同一 MBP 执行环境复核基础设施盘点入口时，发现当前 UID 501 在 passwd 数据中无用户项。`ssh -G` 因本地身份求值失败，故没有发起网络连接；`crontab -l` 也在本地 UID 检查阶段失败。`scripts/mini_inventory.sh` 已将这类读取失败标成 `UNJUDGEABLE`，不将它们归因为远端不可达或空 crontab。LaunchAgents 目录读到 97 个 plist 文件（其中 `com.local.*` 26 个），仅代表文件清单，不能证明已加载状态。由于完整的同一时点快照字段不可读，未刷新快照册。详见 `tasks/PROGRESS.md` 的 2026-11-07 记录及 `tests/test_runtime_snapshot_audit.py` 合同测试。
