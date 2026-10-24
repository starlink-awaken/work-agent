# omlxc 路由表死引用与失血点 —— 只读证据（2026-10-24）

> [已验证] 全文读数来自下列实测，未动任何配置、库以 `mode=ro` 打开。
> 测量时刻：2026-10-24T08:20Z（约）；测量宿主：mini（Mac-mini，macOS 27.0）＋ SSH `mbp` 只读取数。
> 触发：`python3 scripts/model_gateway_probe.py --mode offline --fail-on-config-drift` → **exit 2**。

## 1. 三处死引用（「按名引用的名字在 `models` 里不存在」）

对象：MBP 与 mini 共管但本报告判据取 **mini 本机** `~/.config/omlxc/config.toml`
（同路径在两台机器上是两份世界；本报告只声明 mini 侧。引用核对脚本见 §4 口径）。

| 位置 | 死引用 | models 里的近亲 | 定性 |
|---|---|---|---|
| `presets.chat`（:810） | `qwen-3.8-27b` | `qwen3.8-27b-splash`（:213，非同名，不能自动顶替） | 死配置，**无触发流量**（§2） |
| `fallbacks.mythos-fast`（:797） | `qwythos-9b-claude-mythos-5-1m-mlx-oq8-mtp` | `mythos-fast`（:355，门面名） | **有实害**：兜底链断了 ≥29 天（§3） |
| `fallbacks.embed-bge-m3`（:800） | `bge-m3-mlx` | `embed-bge-m3`（:415，门面名） | 死配置（embed 匿名落点活着） |

根因：2026-09-25/26 模型清理删除 `[[models]]` 条目时**未同步 `policies` 桶**；
config.toml:120 注释自证（「原值 qwen/qwen3.8-27b 已在模型清理中删除」），
:776 注释「只登记现存键，目标均实测存在」随之说谎。
`ollama_fallbacks` 桶干净（Ollama 名字空间另算）。

## 2. 请求账实测（MBP `~/.config/omlxc/state.db`，window 2026-10-10 → 10-24）

表：`request_metrics`（31,749 行全史）＋ `route_audits`。

- 指名 `qwen-3.8-27b` 的请求：**0 条**；全史亦无任何 qwen/splash/chat 命名请求
  ⇒ `presets.chat` 死引用从未被触发，客户端走匿名（不传模型名）。
- 匿名请求实际落点（`route_audits.selected_placement_id`）：`mythos-fast-local` **3154** ·
  `embedding-local` 52 · `embedding--macmini-m4pro-24g-ollama` 17 ·
  `minicpm-v-4.6--…` 12 · `qwen3.6-35b-a3b-splash--…` 8。
- 指名 `mythos-fast`：23 次全成；但同批 route_audits 显示 32 个候选全拒 `model_mismatch`
  ⇒ 与 §5.42 实测一致，靠唯一可用落点活着。
- 匿名失败码分布：**`no_candidate` 1090** · `backend_failure` 47 · `unavailable` 6 · `timeout` 5 · `no_capacity` 1。

## 3. 失血点定性

`fallbacks.mythos-fast` 本应在 `mythos-fast-local` 不可用时段兜底匿名主力流量；
其值是死引用 ⇒ **一次都没接住** ⇒ 1090 次 `no_candidate` 期间匿名请求没有第二条路。
兜底链断裂起点 = 2026-09-25 模型清理 ⇒ **≥29 天**。

## 4. 口径与可复跑命令

```bash
# 死引用核对（mini 本机）
python3 scripts/model_gateway_probe.py --mode offline --fail-on-config-drift   # exit 2
# 请求账（MBP，只读）
sqlite3 'file:~/.config/omlxc/state.db?mode=ro'  # request_metrics / route_audits
#   · 日期过滤用 substr(observed_at,1,10) >= '2026-10-10'（T 分隔，见 §5.42 纪律）
#   · mini 侧同名库 request_metrics 为 0 行 ⇒ 两机账本不可互替
```

## 5. 建议修复（未执行，需授权；并行会话正管此表）

1. `fallbacks.mythos-fast`：改为现存门面名或整条删除（自引用无意义则删）—— **优先**。
2. `presets.chat`：指向实际主力 `mythos-fast`（与默认路由一致），或等并行会话裁决。
3. `fallbacks.embed-bge-m3`：删条目或改指 `embed-bge-m3`。
4. 改后验证：`--fail-on-config-drift` exit 0 ＋ MBP daemon reload 后观察 no_candidate 拒因下降。

## 6. 修复执行与兜底链价值定量（2026-10-24 下午，用户授权后追加）

### 6.1 修复已执行（MBP）[已验证]

- 备份 `config.toml.bak-deadrefs-20261024`（原 sha256 前 16 `620e3906a028069f`）；diff 恰 3 处（删两条死 fallback · `presets.chat → mythos-fast`）；daemon 重启 PID 74768。
- 验证：死引用 0 · probe route_name_missing 0 · `/api/v1/models` 28 模型 23 可路由（mythos-fast 可路由）· 真实 chat/embeddings 请求 HTTP 200 · 请求账 success=1。台账见 `tasks/PROGRESS.md` 2026-10-24 下午条目。

### 6.2 兜底链价值定量（10-22 宕机窗口复盘）[已验证]

| 窗口（MBP） | 请求 | 成功 | no_candidate |
|---|---|---|---|
| 2026-10-22T08 → 10-23T12（~28h 宕机） | 965 | **5**（0.5%） | **958** |
| 10-23T13 → 10-24T09:21（恢复后） | ~290 | ≈全部 | 0 |
| 修复后 ~6h | 2 | 2 | 0 |

- 958 次失败的候选拒绝明细：`mythos-fast-local` 被拒 **907×`unavailable` ＋ 51×`stale`**；其余 32 候选 **全部** `model_mismatch` ⇒ **整条链无可用候选**。
- ⇒ **死引用修复救不了这类宕机**：旧 fallback 指向同一门面 `mythos-fast`，写对也救不了 unavailable。
- ⇒ 本修复的真实价值＝**消除假配置**（"兜底存在"不再说谎）＋ `presets.chat` 防御性指名修复；**不是**增加韧性。
- ⚠ 时间窗与 §5.77（commit `9d82cee`，「29 小时黑箱…硬编码常量」）吻合 ⇒ 本报告与该调查是同一次事故的两头取证。

### 6.3 遗留结构性缺口（未修，供后续裁决）

**匿名流量 100% 押在单一本地落点 `mythos-fast-local`**：LM Studio 上 4 个 chat 落点（qwen3.6/ornith-1.5/qwen3.8/swift-1.5 splash）对匿名请求全部 `model_mismatch`
⇒ 主力掉线时无跨后端第二候选。这是 §5.77 硬编码常量之外的**第二个结构性问题**。
