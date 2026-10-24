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
