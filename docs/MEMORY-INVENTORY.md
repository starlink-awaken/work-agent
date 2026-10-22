# 记忆组件普查台账（2026-10-21）

**建立：** 2026-10-21 ｜ **触发：** 用户「是否还有其他 memory 工具？如果有，帮我也纳入体系」
**更新：** 2026-10-22 —— 补 §8「脱敏前副本层」暴露面（活体面已清零，风险转移到 `~/.local/state` 的备份与隔离区）。
**更新：** 2026-10-22 —— **订正采样主机**：本台账未标注采样主机，导致下述体量被当成本机现状引用。见 **§9**。
**性质：** 事实台账与**证据基线**，**不是**执行授权。后续任何记忆架构改动仍需按本仓红线逐项批准。
**方法：** ① 按目录名特征全盘普查（1451 个候选根 → 239 个记忆类目录）② 独立 sub-agent 按**内容特征**交叉覆盖 ③ 对影响决策的关键断言逐条独立复核。
**判据纪律：** 分类与判定**不采信单一来源**；sub-agent 的每条关键断言都由主 agent 独立复核后才采信（见 §5）。

> ⚠️ **采样主机（2026-10-22 订正）**
>
> **本台账的数字描述的不是本机（Mac-mini）。** 台账原文通篇用「本机」指代采样对象，但**从未写明是哪台机器** ——
> 于是 §1/§2/§8 的体量（`funes` 8.8 GB、`kilo.db` 20 GB、`agent-sessions` 38.1 GB、`~/.local/state` 9.64 GB）
> 被后续文档直接当作 mini 的现状引用，这是一次已经发生的**引用错误**。
>
> - 订正结论与逐条对照：**§9 本机对照**
> - 可复现的复核入口（只读）：`python3 scripts/memory_layer_probe.py --mode inventory`
> - 边界：§1/§2/§4 的**结构与分类判断**仍然有效（那部分不依赖具体主机）；
>   **体量数字必须按 §9 重新读**，且注意 `~/Workspace` 与 `~/Documents` 是两台机器共有的路径，
>   同一路径在两侧的体量也可能不同。

---

## 0. 一句话结论

**采样机（**非本机 mini**，见 §9）上真实存在的"真记忆层"是 14 套，不是此前统计的 9 套。** 增量全部来自这次普查，其中两处是对既有判断的**纠正**（`.claude-mem` 不是空壳、`.minerva` 不是空壳）。

但**体量最大的一份记忆语料不在记忆层里**：`~/.local/share/kilo/kilo.db` = **20.0 GB**、39,868 条 message、165,195 条 part，且**今天仍在写入**。它不是"记忆层"，但它是**会话原始底料**——记忆体系的写入侧目前几乎不覆盖它。

另有 **2 处归属冲突**必须在上层方案里裁决（本台账不裁决，只登记）：

| 冲突 | 事实 | 与"五组一刀切"的冲突点 |
|---|---|---|
| **Orca 越界** | Orca v1.4.227 常驻守护进程，`ai-vault/session-search.sqlite` = 1.46 GB，**9,799 会话 / 762,123 消息 / FTS5 全文索引 / 2,474,585 词表**，覆盖 **20 个 agent**（kiro 6843 / claude 510 / codex 503 / hermes 450 / opencode2 372 …），21:32 仍在写 | 架构定义 Orca 是**Worker 手脚（TUI 监督）**，它却跑着全场最宽的会话检索层 —— **抢记忆海马体的活** |
| **偏好 SSOT 竞争** | 用户画像/偏好**至少 10 份**独立维护：`.omo/_knowledge/facts/personal-preferences.jsonl` / `.codex/memories/memory_summary.md` / `.claude/projects/…/memory/` / `~/.minimax/memory/user.md` / `~/.claude/LIFEOS/USER/` / `.trae/memory/user_profile.md` / `.workbuddy/memory/*_memory.md` / `.qwen/global-memory.md` / `.openclaw/workspace/MEMORY.md` / `~/Documents/@个人/_entities/facts/05-rule.yaml` | 记忆海马体（MOS/GBrain）被定为唯一归口，但**10 份在平行维护** |

---

## 1. 真记忆层（14 套）

| # | 落点 | 体积 | 活跃度 | 存什么 | 与海马体的关系 |
|---|---|---|---|---|---|
| 1 | `~/.funes/memory/chunks.lance` | 8.8 GB | 活（每小时） | 350 万 chunk / 5849 会话；本地 bge-small embedding + rerank | **检索型**，覆盖 3 个 harness |
| 2 | `~/Workspace/projects/knowledge/kairon/packages/mos/` | — | **从未激活** | 联邦控制平面；155 raw / 12 theta；`bos://memory/mos/*` | **海马体本体** |
| 3 | `~/.gbrain/brain.pglite` | 58 MB | 停写 10-09 | PGlite 嵌入 Postgres + ollama `nomic-embed-text`(768维) + embedding | **海马体后端**（registry 已写明 `MOS_LIVE_GBRAIN=1`） |
| 4 | `~/.claude/LIFEOS/MEMORY/` | 332 MB | **5 个记忆 hook 全未注册 → 回路停摆** | kb-v3：`type`×`status`×quality + 8 种 typed edge + 四层 Tier | 独立实现（`Type is data, tier is permission`） |
| 5 | `~/Workspace/.omo/state/agent-beliefs/` | 348 KB | 活 | 第二套 MOS：29 belief / 677 校准 / 323 决策 | **与 #2 同命名空间不同实现** |
| 6 | `~/.kiro/crew/memory.db` | 6.6 MB | 停写 10-04 | **502 episodic + 91 semantic + 593 revisions + 594 events**；附 `qwen3-embedding-0.6b.gguf` 609 MB | **本机唯一有内容的语义记忆** |
| 7 | `~/.claude-mem/` | 472 MB | **冻结 04-29** | 7,703 observations + 1,752 prompts + **chroma 51,002 embedding / 599,149 metadata** | **纠正：不是空壳，是冻结的完整层** |
| 8 | `~/minerva/knowledge.db` + `vectors/entities.lance` | 332 KB | 空 | 双时态 `entities`(valid_from/valid_until/superseded_by) + `relations` + FTS5 + 向量仓 | **纠正：schema 完整、0 实体，是"没喂数据"不是"没实现"** |
| 9 | `~/Documents/@*/_entities/facts/`（8 域 YAML SSOT） | — | 活 | `04-structure/05-rule/06-info/07-relation/08-indicator`；含完整 ontology 文件集 | 域级 SSOT |
| 10 | `~/Workspace/.omo/_knowledge/` | 34 MB | 活 | decisions 431 / retros 604 / audits 236 / facts 3 条 | 知识层 |
| 11 | `~/.metaos/data/metaos.db` | 164 KB | 停写 09-27 | `decisions` 14 + `principles_v2`（version/superseded_by/verification_count）+ h_sessions 78 | 与 MOS `agent_belief` **同构，应合并而非并列** |
| 12 | `~/.swarm/memory.db` | 168 KB | 空 | `provenance_type ∈ {user_claim, agent_output, system_observation, tool_result}` + 五分法 + expires_at | **设计蓝本**（对应 MOS ADR-323），0 行 |
| 13 | `~/.grok/memory-v2/` | 2.0 MB | 全表 0 行 | 19 表：audit / inbox_notes / hidden_observations / quarantined_paths / tombstones / consolidation_lock | **设计最完整**（forget/quarantine/audit 三段式），数据为零 |
| 14 | `~/.trae/memory` · `~/.workbuddy/memory` · `~/.qwen/*` | 20–28 KB | 陈旧（07-03 / 09-16 / 09-11） | 三份独立维护的用户画像 | **重复**，应并入 `preference_self` 单一归口 |

---

## 2. 会话原始底料与检索索引（不是记忆层，但是语料矿）

| 落点 | 体积 | 活跃 | 说明 |
|---|---|---|---|
| `~/.local/share/kilo/kilo.db` | **20.0 GB** | 活（21:43） | 165,195 part / 39,868 message / 121 session |
| `~/.local/share/mimocode/mimocode.db` | 1.2 GB | 活（21:43） | 325,211 part / 54,738 message / 8,734 session / 8,336 `claude_import` / `memory_fts` 108 |
| `~/Library/Application Support/orca/ai-vault/` | 1.46 GB | 活（21:32） | 见 §0 冲突表 |
| `~/.config/superpowers/conversation-index/` | 32 MB | 活 | `exchanges` 5,097 + `tool_calls` 9,283 + sqlite-vec `vec_exchanges_chunks` |
| `~/.copilot/session-state/` | 5.1 GB | 10-17 | 每会话目录含 `workspace.yaml` + `rewind-file-snapshots` + `checkpoints`（**文件内容快照**） |
| `~/.kiro/sessions/cli/` | 41 MB / 16,903 | 活 | Kiro CLI 会话（最活跃的 agent） |
| `~/.codex/sessions` · `archived_sessions` | 3.4 + 2.9 GB | 活 | 已知 |
| `~/.grok/sessions` · `~/.kimi-code/sessions` · `~/.factory/sessions` | 1.9 + 1.1 + 0.2 GB | 活/陈旧 | — |
| `~/.codebase-memory/` · `~/.cache/codebase-memory-mcp/` | 1.1 + 1.9 GB | — | 4 套代码索引 ≈ 11 GB 重复编码 |
| `~/.zvec-grep/` · `~/.tokensave/` | 8.1 GB · 222 MB | — | 代码检索索引 |
| `~/.kems/graph.sqlite` | 168 KB | 停写 08-01 | `entities` 5（带 `evidence_span`/`confidence`/`review_state`）+ `extraction_runs` 15 —— **实体抽取带原文证据**，链路跑通过 |

---

## 3. 日志观测层

`~/.hermes/` 4.8 GB（**只有框架代码，5 个 memory 插件空壳**）· LifeOS PULSE 817 MB + Observability 163 MB · MEMORY/OBSERVABILITY 93 MB · STATE/events.jsonl 67 MB · LEARNING/FAILURES 167 MB · `.omo/_knowledge` audits+retros 11.9 MB · `~/.local/share/zhixing-controller/artifacts` **11 GB / 606,791 文件**（recovery 工件）· `~/.local/state/omostation/prod/event-ledger.sqlite3` 3 MB

---

## 4. 休眠 / 空壳 / 异人设（阶段4 清理候选）

| 落点 | 体积 | 判定 |
|---|---|---|
| `~/.openclaw/` | 68 KB + 2.5 MB | **异人设残留**：`MEMORY.md` 写「用户：隔壁老王 / Mac-mini-2.local / 2026.2.2-3」，与当前身份不符 |
| `~/.claude/MEMORY/`（PAI 遗留） | 2.9 GB | 2026-03 后未动 |
| `~/.claude/PAI/MEMORY/` | 328 MB | 与 `LIFEOS/MEMORY` 同一 inode（软链），非双份 |
| `~/.claude-mem/` | 472 MB | **冻结**（非空壳）—— 见 §1 #7 |
| `~/.cagent/memory/*`（6 个版本目录） | 320 KB | 各 0 行 |
| `~/.semantic_search/` | 87 MB | 只有 MiniLM 权重，无索引 |
| `~/.mem0/` | 4 KB | 只有 user_id（registry `MOS_MEM0=0`） |
| `~/.letta/` · `~/.astrbot/data/knowledge_base` · `~/.sankuai/…/t_memory` · `~/.unsloth/…/rag.db` | 小 | 0 行 |
| `~/.opencontext/` | 32 KB | 0 文档 |
| `~/.minerva/` | 2.4 MB | **空但 schema 完整** —— 见 §1 #8 |
| `~/.opencode-supermemory.log` | 416 KB | 每次会话打印「SUPERMEMORY_API_KEY not set → 插件禁用」 |

---

## 5. 独立复核记录（sub-agent 断言 → 主 agent 复核）

| sub-agent 断言 | 复核结果 |
|---|---|
| `.kiro/crew/memory.db` 502 episodic + 91 semantic + 593 revisions | ✅ 逐条复核一致 |
| `mimocode.db` 54,738 message / 8,734 session / memory_fts 108 | ✅ 一致 |
| `kilo.db` 19.1 GB | ✅ 实测 20,038,116 KB ≈ 20.0 GB |
| `kems/graph.sqlite` entities 5 / extraction_runs 15 | ✅ 一致 |
| `swarm/memory.db` memory_entries 0 | ✅ 一致（0 行，设计参考而非数据源） |
| `minerva/knowledge.db` 路径 `~/.minerva/` | ⚠️ 路径实为 **`~/minerva/`**（非 `~/.minerva/`） |
| `grok/memory-v2/memory_state.sqlite` 路径 | ⚠️ 实为 `~/.grok/memory-v2/workspaces/<id>/memory_state.sqlite`（按工作区分目录） |
| `.claude-mem` 不是空壳 | ✅ 采信（chroma 51,002 embedding） |
| `.openclaw` 异人设 | ✅ 采信（「用户：隔壁老王」） |

**方法教训：** sub-agent 有两处路径写错但结论正确 —— 说明**"结论"与"路径"必须分别核验**，前者可信度高、后者需逐条对。

---

## 6. 本台账不裁决的三件事（留给上层方案）

1. **Orca 的会话检索层收编还是下线** —— 架构定义它只做 TUI 监督，但 1.46 GB 20-agent 检索层是现成资产。
2. **偏好 SSOT 归口路径** —— 10 份平行维护，`preference_self` 是唯一归口，但落点在 Documents / MOS / mavis memory 之间需择一。
3. **会话原始底料（kilo 20 GB / mimocode 1.2 GB）是否作为观察写入侧的上游** —— 这是记忆体系目前最缺的一段（写入侧只覆盖少数 agent）。

---

## 7. 相关产物

- 检查器：`scripts/memory_secret_scan.py`（两档密钥闸，判据独立于被验对象）＋ `tests/test_memory_secret_scan.py`（14 项）
- 密钥暴露面处置记录：`tasks/PROGRESS.md`「记忆体系密钥暴露面」段（2026-10-21 21:37 → 2026-10-22 08:05）
- 上层方案（**未启动**）：记忆海马体收敛计划 + 里程碑 —— 待本轮现有工作收口后另起

## 8. 2026-10-22 补记：本台账描述的是「结构」，不等于「暴露面已收口」

本台账 §1/§2 讲的是记忆层与语料矿的**结构**。但结构完整 ≠ 暴露面已收口。
2026-10-22 复扫时，接连发现**四个「静默零」**——工具报告「干净」，实际要么没扫，要么闸门没在判定：

| # | 静默零 | 后果 |
|---|---|---|
| ① | 文本模式扫二进制 | `.lance` / `.sqlite` 假阴性 |
| ② | 面路径指向单文件 | `os.walk` 对文件产出为空 → 零命中 |
| ③ | 面路径是逗号聚合 | `os.path.exists(整串)` 恒 False → **整个面被跳过** |
| ④ | 登记表解析依赖 PyYAML | 解析失败静默返回空 → **Tier1 闸门永不可能阻断** |

③ 直接导致 `agent-sessions`（21 个根）与 `agent-configs` **一次都没真正跑过** ——
而那正是 agent 会话语料的所在面。④ 只在本机不暴露：PyYAML 装在 user site-packages，
CI 机器与 `/usr/bin/python3` 都没有 → 闸门静默退化成「永远放行」还打印「✅ Tier1 零命中」。

**校正后的全机实读**：

| 面 | 文件 | 体积 | Tier1 | Tier2 |
|---|---|---|---|---|
| `mavis-sessions` | 191 | 38.9 MB | 0 | 0 |
| `mavis-runtime-db` | 6 | 162.1 MB | 0 | 6 |
| **`agent-sessions`** | 241,570 | **38.1 GB** | **995** | 13,576 |
| `agent-configs` 差集 | 36,955 | 1.78 GB | **65** | 373 |
| `local-state`（备份 + 隔离区） | 23,766 | 9.64 GB | **873** | 4,583 |

**全机 Tier1 合计约 1,933 处** —— 活的 agent 会话与配置面（1,060 处）比备份副本（873 处）还多。
其中 `agent-configs` 差集含**活体配置**（`~/.factory/settings.json`、`~/.reasonix/.env`、`~/.reasonix/config.json` 等）。
`agent-sessions` 的 Tier1 集中在 `~/.gemini`(343)、`~/.claude/projects`(184)、`~/.copilot/session-state`(156)
三个根 —— 与 §2 所列语料矿一致。
三个副本区 `secret-sanitize-backup-20261021-210650`（5.54GB，Tier1 769）、
`funes-stale-quarantine-20261021`（2.96GB，Tier1 14）、`minimax-secret-backup-20261021-220818`（95MB，Tier1 65）
是 §2 所列语料矿（codex / claude / mavis 会话原文、funes 索引分片）的**脱敏前副本**。

- 命中指纹 19 个，其中 **10 个属现行有效密钥**（zhipu-leak-01/02/03、zhipu、scnet、github-gh、search-brave/tavily/firecrawl、kiwivm-bwg2）；
  zhipu 系 4 个指纹独占 **70%** 命中。
- **副本比活体更危险**：活体有闸门在扫，副本没有；而副本的唯一用途是回滚，回滚恰好是把明文带回来的动作。
- **原设计的缺口**：面清单只列了「谁在用记忆」，没列「谁在留旧稿」。已补 `mavis-runtime-db` 与 `local-state` 两个面
  （`local-state` 刻意设为非快面 —— 慢，但不能不扫），并修掉四个静默零。
- **工具的 Tier2 通道对会话面噪声大**（会话里出现密钥形态字面量即被记 Tier2），因此 `--strict` 不适用于会话面 ——
  Tier2 必须人工分诊，不能自动阻断。

> 本节只登记事实与已落地的修复。**暴露怎么处置（清副本 / 脱敏活体 / 先轮换现行密钥）尚待用户拍板**，
> 密钥轮换需在各自厂商后台操作，非本机可完成。处置前，闸门会持续报红 —— 那是事实，不是误报。

---

## 9. 2026-10-22 订正：采样主机未标注导致的引用错误

### 9.1 发生了什么

本台账 §1/§2/§8 通篇用「本机」指代采样对象，但**从未写明是哪台机器**。2026-10-22 的两份独立只读勘查
（记忆与知识层、算力与硬件舰队）各自测出同一件事：

> **这些数字在 MacBook Pro 上，不在 Mac-mini 上。**

后果是 §1/§2/§8 的体量被当作 mini 的现状被后续文档引用 —— 一处已经发生的引用错误。
本节订正它，并给出可复现的复核入口。

### 9.2 订正后的读法

| 维度 | 结论 | 依据 |
|---|---|---|
| **§1「14 套真记忆层」** | 在 **MBP** 上是 14 套；**在 mini 上只有 7 套落地**（`funes` / `gbrain` / `orca` / `kilo` 大矿 / `mimocode` / `minerva` / `metaos` / `swarm` / `grok-memory-v2` / `trae` / `kems` 均不在 mini） | 逐条 `ls`/`du` 实测，见 §9.3 |
| **§2 语料矿** | `kilo.db` 20.0 GB、`mimocode.db` 1.2 GB、`orca/ai-vault` 1.46 GB **全部不在 mini** | 同上 |
| **§8 暴露面** | `agent-sessions` 38.1 GB / 241,570 文件 → mini 上按扫描器面清单实测 **16/19 根存在、合计 ≈9.2 GB**；`local-state` 9.64 GB → mini 上 **118 KiB**（MBP 侧实测 8.5 GB）；`~/.local/state/omostation/prod/event-ledger.sqlite3`（事件账本）**不在 mini** | 本轮双机 `du` + 扫描器面清单直算 |
| **§1/§4 的结构与分类判断** | **仍然有效** —— 那部分不依赖具体主机 | 不受采样主机影响 |

> ⚠️ `~/Workspace` 与 `~/Documents` 是**两台机器共有**的路径。同一路径在两侧的体量也可能不同
> （例：`~/Workspace/.omo/state/agent-beliefs/` 台账记 348 KiB，mini 实测 2.1 MiB）。
> 因此「共享路径」不等于「共享读数」。

### 9.3 关键差异逐条对照（mini 实测，2026-10-22 · 探针输出）

> 体量口径：探针按**文件实际字节**累加（`du` 的块分配口径会偏大，两者差异已在下表体现）。

| 台账声明 | 台账体量 | mini 实测 | 差 |
|---|---:|---|---|
| `~/.funes/memory/chunks.lance` | 8.8 GB | **不存在** | 整条缺失 |
| `~/.local/share/kilo/kilo.db` | 20.0 GB | 2.4 MiB | 差 4 个数量级（**同名不同物**） |
| `~/.local/state`（备份 + 隔离区） | 9.64 GB | 118 KiB | 差 5 个数量级 |
| `~/.local/state/omostation/prod/event-ledger.sqlite3` | （§3 事件账本 3 MB） | **不存在** | 事件账本不在 mini |
| `~/Library/Application Support/orca/ai-vault/` | 1.46 GB | **不存在** | 整条缺失 |
| `~/.local/share/mimocode/mimocode.db` | 1.2 GB | **不存在** | 整条缺失 |
| `~/.copilot/session-state/` | 5.1 GB | 370 B | 差 7 个数量级 |
| `~/.grok/sessions` | 1.9 GB | 36 KiB | 差 5 万倍 |
| `~/.zvec-grep/` | 8.1 GB | 244 MiB | 差 34 倍 |
| `~/.codex/sessions` | 3.4 GB | 354 MiB | 差 10 倍 |
| `~/.openclaw/` | 68 KB + 2.5 MB | 253 MiB | 差 100 倍 |
| `~/.hermes/` | 4.8 GB | 2.5 GiB | 接近（结构结论仍成立） |
| `~/Workspace/.omo/state/agent-beliefs/` | 348 KiB | 2.1 MiB | 差 6 倍（共享路径，两侧读数不同） |
| `~/.claude-mem/` | 472 MB | 459 MiB | **一致** |
| `~/.semantic_search/` | 87 MB | 87.1 MiB | **一致** |

### 9.4 可复现的复核入口

```bash
# 台账跨机对照（只读；输出每条声明路径在本机的存在性与实测体量）
python3 scripts/memory_layer_probe.py --mode inventory

# 知识摄入边界（只读；单位域/家庭域是否落在个人检索层覆盖范围内）
python3 scripts/memory_layer_probe.py --mode ingest

# 机器可读
python3 scripts/memory_layer_probe.py --mode all --json
```

探针读的就是**本文**（从 markdown 里抽路径与体量），因此台账改动后复核结果自动跟随，不会产生第二份真相。
它**只读**：不写文件、不改配置、不触碰记忆面（合同测试 `tests/test_memory_layer_probe.py` 锁住这一点）。

**mini 上的实测结论**：台账声明 66 条路径，可解析 62 条，本机存在 35 条 —— **按条数命中率 56%，
看起来过半，容易被忽略**；但**按体量算，声明合计 41.6 GiB vs 本机实测 5.3 GiB = 12.7%**。
**按条数会骗人，按体量才看得见。**

### 9.5 本节不裁决的事

本节只订正**事实口径**，不改变台账原有的三项待裁决事项（见 §6：Orca 收编还是下线、偏好 SSOT 归口、
会话原始底料是否作为写入侧上游）。上层方案见
[`docs/2026-10-22-GLOBAL-ITERATION-PLAN.md`](2026-10-22-GLOBAL-ITERATION-PLAN.md) §4.3。
