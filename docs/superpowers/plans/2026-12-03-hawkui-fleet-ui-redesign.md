# HawkUI-Fleet 面板全面优化 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 HawkUI-Fleet 运维面板（`http://127.0.0.1:3000`）的视觉层与信息架构全面重做 —— 机器墙优先、深色现代化令牌体系、四个界面全部重建，并新增 1 个只读全舰队聚合端点。

**Architecture:** 前端保持零构建（本地 vendor Vue3 + ECharts），模板重建 + CSS 令牌体系重写 + app.js 计算层重写；后端只在 `hawkui/server.py` 增加 1 个只读聚合端点 `GET /api/fleet/trend`（复用既有 `read_history()`），60s 内存缓存，不写任何状态文件。

**Tech Stack:** Python 3.12 + aiohttp（仅此一依赖）· Vue 3.5 global build · ECharts 5.5.1 · 原生 CSS 自定义属性 · unittest + node:test

**规格文档：** `work-agent/docs/superpowers/specs/2026-12-03-hawkui-fleet-ui-redesign-design.md`

## Global Constraints

以下每条都来自规格文档 §1「不可违反的不变量」，**每个 Task 隐含包含本节**：

1. **只读**：`fleet-ops` 产物只读；面板永不写 `state.json` / `history.jsonl` / `alerts.json`。新增端点只读。
2. **观测语义不丢**：新鲜度（state/age）、来源（collector/transport）、结果（result）、失败原因（reason）必须显式呈现；计划关机 / 暂时失联 / 服务未就绪 / 真实故障分别呈现。
3. **契约测试不破**（改造后必须全绿）：
   - `fleet-ops/tests/test_hawkui_naming.py:67-73` —— `index.html` 必须保留字符串 `:value="h.id">{{ hostLabel(h) }}`、`{{ hostLabel(detail) }}`、`{{ hostLabel(h) }}`、`ID {{ h.id }}`
   - `fleet-ops/tests/hawkui_naming.test.cjs` —— 拓扑 tooltip 恰好 9 处 `escapeHtml` 覆盖、`formatter({dataType:'edge'})` 返回空串、`formatter` 产出的 HTML 以 `<b>${escaped}</b>` 开头
   - `fleet-ops/tests/test_hawkui_service_health.mjs` —— 总览轮询语义（立即轮询 / 不并发 / 仅总览轮询 / 回总览刷新 / 卸载 abort / FRESH·STALE·UNAVAILABLE·DISABLED 四态）
4. **零构建**：只用 `web/vendor/vue.global.prod.js` 与 `web/vendor/echarts.min.js`；不引 CDN、不引构建链、**不加 Python 依赖**。
5. **改动范围**：`~/Project/fleet-ops/hawkui/`（`web/index.html`、`web/style.css`、`web/app.js`、`server.py`）+ `~/Project/fleet-ops/tests/` 新增测试。**不触碰** fleet-ops 仓内他人未提交改动（`config/`、`inventory/`、`tools/`、`tests/test_drift_schedule.py` 等）。
6. **不提交 git**（用户未要求）；改动就地生效于 `http://127.0.0.1:3000`。
7. **颜色语义解耦**：状态色（`--ok/--warn/--crit/--idle`）只表状态；维度色（zone / 图表系列）只表分组；指标条按阈值状态着色。**同一颜色不得跨语义复用。**
8. **字号下限**：正文 ≥13px；徽章 ≥12px；11px 仅允许等宽技术标识（稳定 ID / 时间戳）。

---

## File Structure

| 文件 | 责任 | 动作 |
|---|---|---|
| `fleet-ops/hawkui/server.py` | 后端：快照 / 历史 / 拓扑 / 服务健康 / exec / notify / **新增舰队趋势聚合** | 修改（新增函数与路由） |
| `fleet-ops/hawkui/web/style.css` | 全部视觉：令牌 + 组件样式 | 全文重写 |
| `fleet-ops/hawkui/web/index.html` | 四界面模板骨架 | 全文重写（保留契约字符串） |
| `fleet-ops/hawkui/web/app.js` | 数据计算 + 渲染 + 交互 | 大幅重写 |
| `fleet-ops/tests/test_hawkui_fleet_trend.py` | 聚合正确性 + 只读断言 | 新建 |
| `fleet-ops/tests/test_hawkui_ui_contract.py` | 前端结构与令牌合同 | 新建 |

---

## Task 1: 只读全舰队聚合端点

**Files:**
- Modify: `fleet-ops/hawkui/server.py`（新增 `build_fleet_trend` / `fleet_trend_cached` / `h_fleet_trend` + 路由）
- Test: `fleet-ops/tests/test_hawkui_fleet_trend.py`（新建）

**Interfaces:**
- Consumes: 既有 `read_history(hours: float) -> list[dict]`（`server.py:117`）
- Produces:
  - `build_fleet_trend(hours: float = 24) -> dict`（模块级，供 AST 式测试抽取）
  - `fleet_trend_cached(hours: float, ttl: float = 60.0) -> dict`
  - `GET /api/fleet/trend?hours=<1..48>` → `dict`

- [ ] **Step 1: 写失败测试**

新建 `fleet-ops/tests/test_hawkui_fleet_trend.py`：

```python
"""全舰队趋势聚合的离线合同；只读断言确保不写状态文件。"""
import ast
import json
import math
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def server_functions(*names, **bindings):
    tree = ast.parse((ROOT / 'hawkui/server.py').read_text())
    functions = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in names]
    assert len(functions) == len(names)
    env = dict(time=time, json=json, math=math)
    env.update(bindings)
    exec(compile(ast.Module(body=functions, type_ignores=[]), 'hawkui/server.py', 'exec'), env)
    return env


RECORDS = [
    {"ts": 1000, "a": {"cpu_used_pct": 10.0, "mem_used_pct": 50.0},
     "b": {"cpu_used_pct": 30.0, "mem_used_pct": 60.0}},
    {"ts": 1001, "a": {"cpu_used_pct": 20.0, "mem_used_pct": None},
     "b": {"cpu_used_pct": 40.0, "mem_used_pct": 70.0}},
]


class FleetTrend(unittest.TestCase):
    def build(self, records):
        env = server_functions('build_fleet_trend', read_history=lambda hours: records)
        return env['build_fleet_trend'](hours=24)

    def test_percentile_interpolates(self):
        env = server_functions('_percentile')
        p = env['_percentile']
        self.assertIsNone(p([], 0.5))
        self.assertEqual(p([5.0], 0.95), 5.0)
        self.assertAlmostEqual(p([0.0, 10.0], 0.5), 5.0)
        self.assertAlmostEqual(p([0.0, 10.0], 0.95), 9.5)

    def test_aggregates_p50_p95_max_and_skips_missing(self):
        trend = self.build(RECORDS)
        self.assertEqual(trend["ts"], [1000, 1001])
        self.assertEqual(trend["cpu"]["p50"], [20.0, 30.0])
        self.assertEqual(trend["cpu"]["p95"], [29.0, 39.0])
        self.assertEqual(trend["cpu"]["max"], [30.0, 40.0])
        # a 的 mem_used_pct 缺值 → 该时刻只算 b
        self.assertEqual(trend["mem"]["p50"], [55.0, 70.0])
        self.assertEqual(trend["sampled"], [2, 2])

    def test_reports_unavailable_metrics(self):
        trend = self.build(RECORDS)
        self.assertIn("disk_used_pct", trend["unavailable_metrics"])
        self.assertIn("net_tx_kbps", trend["unavailable_metrics"])

    def test_worst_records_host_and_timestamp(self):
        trend = self.build(RECORDS)
        self.assertEqual(trend["worst"]["cpu_used_pct"]["id"], "b")
        self.assertEqual(trend["worst"]["cpu_used_pct"]["value"], 40.0)
        self.assertEqual(trend["worst"]["cpu_used_pct"]["ts"], 1001)

    def test_empty_window_returns_empty_series(self):
        trend = self.build([])
        self.assertEqual(trend["ts"], [])
        self.assertEqual(trend["cpu"]["p50"], [])

    def test_build_is_read_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            sample = Path(tmp) / "history.jsonl"
            sample.write_text(json.dumps(RECORDS[0]) + "\n")
            before = (sample.stat().st_mtime_ns, sample.stat().st_size)
            env = server_functions('build_fleet_trend',
                                   read_history=lambda hours: [json.loads(sample.read_text())])
            env['build_fleet_trend'](hours=24)
            after = (sample.stat().st_mtime_ns, sample.stat().st_size)
            self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd ~/Project/fleet-ops && uv run --python 3.12 python -m unittest tests.test_hawkui_fleet_trend -v`
Expected: FAIL —— `AssertionError` 于 `server_functions('build_fleet_trend')`（函数不存在）

- [ ] **Step 3: 实现聚合函数**

在 `fleet-ops/hawkui/server.py` 顶部常量区（`WEB_DIR` 附近）后追加：

```python
FLEET_TREND_METRICS = ("cpu_used_pct", "mem_used_pct", "load_per_core", "net_rx_kbps")
FLEET_TREND_UNAVAILABLE = ("disk_used_pct", "net_tx_kbps")
_FLEET_TREND_CACHE = {"at": 0.0, "hours": None, "data": None}
```

在 `read_history` 之后追加：

```python
def _percentile(values, q):
    """线性插值分位数；空输入返回 None。values 必须已排序。"""
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    pos = (len(values) - 1) * q
    low = math.floor(pos)
    high = math.ceil(pos)
    if low == high:
        return values[low]
    return values[low] + (values[high] - values[low]) * (pos - low)


def build_fleet_trend(hours: float = 24) -> dict:
    """全舰队历史聚合（只读）。history.jsonl 无 disk/net_tx 样本，故不产出该两项。"""
    records = read_history(hours=hours)
    ts, sampled = [], []
    series = {m: {"p50": [], "p95": [], "max": []} for m in FLEET_TREND_METRICS}
    worst = {}
    for rec in records:
        ts.append(rec.get("ts", 0))
        hosts = {k: v for k, v in rec.items() if k != "ts" and isinstance(v, dict)}
        sampled.append(len(hosts))
        for metric in FLEET_TREND_METRICS:
            values = []
            best = None
            for host_id, payload in hosts.items():
                raw = payload.get(metric)
                if not isinstance(raw, (int, float)) or isinstance(raw, bool):
                    continue
                values.append(float(raw))
                if best is None or raw > best[1]:
                    best = (host_id, float(raw))
            ordered = sorted(values)
            series[metric]["p50"].append(_percentile(ordered, 0.5))
            series[metric]["p95"].append(_percentile(ordered, 0.95))
            series[metric]["max"].append(ordered[-1] if ordered else None)
            if best is not None:
                current = worst.get(metric)
                if current is None or best[1] > current["value"]:
                    worst[metric] = {"id": best[0], "value": best[1], "ts": rec.get("ts", 0)}
    return {
        "type": "fleet_trend",
        "hours": hours,
        "ts": ts,
        "sampled": sampled,
        "sample_count": len(records),
        **{m: series[m] for m in FLEET_TREND_METRICS},
        "worst": worst,
        "unavailable_metrics": list(FLEET_TREND_UNAVAILABLE),
    }


def fleet_trend_cached(hours: float, ttl: float = 60.0) -> dict:
    now = time.time()
    cache = _FLEET_TREND_CACHE
    if cache["data"] is not None and cache["hours"] == hours and now - cache["at"] < ttl:
        return cache["data"]
    data = build_fleet_trend(hours=hours)
    cache.update({"at": now, "hours": hours, "data": data})
    return data
```

并在 handler 区追加：

```python
async def h_fleet_trend(request):
    try:
        hours = float(request.query.get("hours", 24))
    except (TypeError, ValueError):
        hours = 24.0
    hours = min(max(hours, 1.0), 48.0)
    return web.json_response(fleet_trend_cached(hours))
```

在 `make_app()` 的路由区追加：`app.router.add_get("/api/fleet/trend", h_fleet_trend)`

确认 `server.py` 已 `import math`（若无则在文件头补上）。

- [ ] **Step 4: 跑测试确认通过**

Run: `cd ~/Project/fleet-ops && uv run --python 3.12 python -m unittest tests.test_hawkui_fleet_trend -v`
Expected: PASS —— 6 项全绿

- [ ] **Step 5: 端到端验证**

Run: `curl -s 'http://127.0.0.1:3000/api/fleet/trend?hours=24' | python3 -m json.tool | head -30`
Expected: `type=fleet_trend`，`ts` 非空数组，`cpu.p50/p95/max` 长度与 `ts` 一致，`unavailable_metrics` 含 `disk_used_pct` 与 `net_tx_kbps`

若 3000 端口跑的是旧进程需重启：`cd ~/Project/fleet-ops/hawkui && .venv/bin/python server.py`（后台）或 `launchctl` 已加载的 agent 重启。

---

## Task 2: 前端 UI 合同测试

**Files:**
- Create: `fleet-ops/tests/test_hawkui_ui_contract.py`（新建）

**Interfaces:**
- Consumes: `hawkui/web/index.html`、`hawkui/web/style.css`
- Produces: 静态合同，约束后续 Task 3/4 的产出

- [ ] **Step 1: 写失败测试**

```python
"""HawkUI 前端结构与设计令牌的静态合同。"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / 'hawkui' / 'web'


def html():
    return (WEB / 'index.html').read_text()


def css():
    return (WEB / 'style.css').read_text()


class UiContract(unittest.TestCase):
    def test_required_anchors_exist(self):
        text = html()
        for anchor in ('data-host-id', 'data-node-type', 'id="fleetTrend"',
                       'id="obsDrawer"', 'id="topoChart"', 'id="hostDetail"'):
            self.assertIn(anchor, text, f'缺少结构锚点 {anchor}')

    def test_naming_contract_strings_preserved(self):
        text = html()
        for needle in (':value="h.id">{{ hostLabel(h) }}', '{{ hostLabel(detail) }}',
                       '{{ hostLabel(h) }}', 'ID {{ h.id }}'):
            self.assertIn(needle, text, f'既有命名契约字符串丢失: {needle}')

    def test_css_defines_token_scale(self):
        text = css()
        for token in ('--bg:', '--surface:', '--ink:', '--ok:', '--warn:', '--crit:', '--idle:'):
            self.assertIn(token, text, f'缺少设计令牌 {token}')

    def test_status_colors_not_reused_for_dimensions(self):
        text = css()
        # 维度色（zone / 图表系列）不得使用状态色变量
        self.assertNotRegex(text, r'--(?:zone|series)[a-z-]*:\s*var\(--(?:ok|warn|crit|idle)\)')
        # 状态语义 class 不得硬编码维度色
        self.assertNotRegex(text, r'\.hostcard\.up[^{]*\{[^}]*#(?:2dd4bf|38bdf8|a78bfa)')

    def test_font_size_floor(self):
        text = css()
        for size in re.findall(r'font-size:\s*(\d+)px', text):
            self.assertGreaterEqual(int(size), 11,
                                    f'字号 {size}px 低于 11px 下限')
        # 徽章/正文不得低于 12px
        for match in re.finditer(r'\.(badge|chip|pill)[^{]*\{[^}]*?font-size:\s*(\d+)px', text, re.S):
            self.assertGreaterEqual(int(match.group(2)), 12,
                                    f'{match.group(1)} 字号 {match.group(2)}px 低于 12px 下限')

    def test_no_hardcoded_legacy_palette(self):
        text = css()
        for legacy in ('#0b1220', '#111a2c', '#1a2438', '#24304a', '#e2e8f0', '#8ea0bb'):
            self.assertNotIn(legacy, text, f'遗留色值 {legacy} 未迁移到令牌')


if __name__ == '__main__':
    unittest.main()
```

- [ ] **Step 2: 跑测试确认失败**

Run: `cd ~/Project/fleet-ops && uv run --python 3.12 python -m unittest tests.test_hawkui_ui_contract -v`
Expected: FAIL —— 多个锚点与令牌缺失

- [ ] **Step 3: 不实现，交由 Task 3/4 满足**

本 Task 只建立闸门，实现见 Task 3（style.css）与 Task 4（index.html）。

- [ ] **Step 4: 记录当前失败项清单**

Run: `cd ~/Project/fleet-ops && uv run --python 3.12 python -m unittest tests.test_hawkui_ui_contract -v 2>&1 | tail -20`
Expected: 列出待 Task 3/4 修复的具体用例名

---

## Task 3: 设计令牌与全局样式层重写

**Files:**
- Modify: `fleet-ops/hawkui/web/style.css`（全文重写）

**Interfaces:**
- Produces: 全部组件使用的 CSS 自定义属性与类名，后续 Task 4/5/6/7/8/9/10 直接引用

- [ ] **Step 1: 写令牌层**

全文重写 `hawkui/web/style.css`，结构固定为：

```
1) :root 令牌块
   - 中性色阶: --bg --surface --surface-2 --surface-3 --border --border-2 --ink --ink-2 --ink-3
   - 状态色:   --ok --warn --crit --idle
   - 维度色:   --zone-home --zone-lab --zone-cloud --zone-mobile --zone-unmanaged
               --series-cpu --series-mem --series-disk --series-load --series-rx --series-tx
   - 字号阶:   --fs-11 --fs-12 --fs-13 --fs-14 --fs-16 --fs-20 --fs-28
   - 间距阶:   --s1(4) --s2(8) --s3(12) --s4(16) --s5(24) --s6(32) --s7(40)
   - 圆角:     --r-chip(6) --r-ctl(10) --r-card(14) --r-modal(18)
   - 阴影:     --shadow-1 --shadow-2
2) reset 与 body
3) 顶栏 .topbar / .brand / .headline / .hchip / .tabs / .conn
4) 页面容器 .page / .section-head
5) 摘要条 .summary / .sum-card / .sum-value / .sum-bar
6) 关注区 .attention / .attn-grid / .attn-card
7) 趋势区 .fleet-trend / #fleetTrend
8) 观测带 .obs-strip / .obs-chips / .obs-chip  + 抽屉 #obsDrawer
9) 工具条 .toolbar / .seg / .search / .more-filters
10) 分组头 .group-head
11) 机器卡 .hostcard / .hc-head / .meter / .tick / .pill
12) 拓扑 .topo-legend / #topoChart / .topo-inspector
13) 管理 .admin / .admin-card / .danger-zone / .alert-group
14) 模态 #hostDetail / .detail-kpis / .kpi / .chart-card
15) 响应式 @media 与 prefers-reduced-motion
```

关键类名契约（后续 Task 必须使用这些名字）：

| 类名 | 用途 |
|---|---|
| `.hchip` `.hchip.ok` `.hchip.warn` `.hchip.crit` `.hchip.idle` | 顶栏全局摘要 |
| `.sum-card` `.sum-value` `.sum-label` `.sum-bar` | 舰队摘要条 |
| `.attn-card` | 需要关注卡片 |
| `.obs-chip` `.obs-chip.ok/.warn/.crit/.idle` | 观测链路 chip |
| `.meter` `.meter-fill` `.meter-tick` `.meter-val` | 指标条与阈值刻度 |
| `.pill` `.pill.ok/.warn/.crit/.idle` | 状态胶囊 |
| `.zone-chip` | 站点 chip（维度色） |
| `.tier-chip` | 层级 chip（维度色） |

- [ ] **Step 2: 跑 UI 合同测试**

Run: `cd ~/Project/fleet-ops && uv run --python 3.12 python -m unittest tests.test_hawkui_ui_contract -v`
Expected: 令牌类用例 PASS；结构锚点类用例仍 FAIL（Task 4 修复）

- [ ] **Step 3: 浏览器目视检查（骨架态）**

Run: `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:3000/style.css`
Expected: `200`

---

## Task 4: index.html 模板骨架重建

**Files:**
- Modify: `fleet-ops/hawkui/web/index.html`（全文重写）

**Interfaces:**
- Consumes: Task 3 的类名；Task 5 将提供的计算属性（见下）
- Produces: 模板锚点 `data-host-id`、`data-node-type`、`id="fleetTrend"`、`id="obsDrawer"`、`id="topoChart"`、`id="hostDetail"`

模板必须使用下列 **app.js 计算属性**（Task 5 实现，命名固定）：

`attention`、`attentionReason(h)`、`groupedHosts`、`group`、`groupOptions`、`statusOptions`、`obsChips`、`obsOpen`、`fleetTrend`、`fleetTrendState`、`upRatio`、`countTier(t)`、`thresholdFor(metric)`、`meterState(metric, value)`、`statusPill(s)`、`observationSummary(h)`、`openHost(h)`、`closeHost()`、`detailRange`、`detailHostNav(delta)`、`setGroup(g)`、`resetFilter()`、`hasFilter`、`topoSelected`、`selectTopoNode(node)`

- [ ] **Step 1: 写模板**

全文重写 `hawkui/web/index.html`，四段结构：

1. **顶栏** `.topbar`：品牌 → `.headline` 全局摘要（`.hchip`×3）→ `.tabs`（总览/拓扑/管理）→ `.conn`（WS 状态 + 新鲜度 + stale 徽章）
2. **总览** `.page`：
   - `.summary` 摘要条（6 张 `.sum-card`）
   - `.attention` 需要关注（`.attn-grid` → `.attn-card`）
   - `.fleet-trend` 舰队趋势（`#fleetTrend` + 区间说明）
   - `.obs-strip` 观测链路（`.obs-chips` → `.obs-chip` × 8）+ 「展开明细」按钮
   - `.toolbar` 工具条（状态分段 + 分组分段 + 搜索 + 更多筛选 + 重置）
   - `.grid-wrap` 分组头 `.group-head` + `.grid` 机器卡（`.hostcard`）
3. **拓扑** `.page`：`.topo-legend` + `#topoChart` + `.topo-inspector`
4. **管理** `.page`：`.admin` 三段（`.admin-card.danger-zone` 执行 / `.admin-card` 告警分组 / `.admin-card` 阈值表）
5. **抽屉** `#obsDrawer`：8 段观测明细（**原有字段一个不删**）
6. **详情** `#hostDetail`：身份来源行 + `.detail-kpis` + 4 张 `.chart-card` + range 选择 + ←/→ 导航

**必须原样保留的契约字符串**（Task 2 测试守护）：

```
:value="h.id">{{ hostLabel(h) }}
{{ hostLabel(detail) }}
{{ hostLabel(h) }}
ID {{ h.id }}
```

其中 `ID {{ h.id }}` 放在机器卡的等宽次要行，`:value="h.id">{{ hostLabel(h) }}` 放在管理页目标机器 `<option>`。

- [ ] **Step 2: 跑合同测试**

Run: `cd ~/Project/fleet-ops && uv run --python 3.12 python -m unittest tests.test_hawkui_ui_contract tests.test_hawkui_naming -v`
Expected: 全 PASS

- [ ] **Step 3: 跑既有命名合同（node）**

Run: `cd ~/Project/fleet-ops && node --test tests/hawkui_naming.test.cjs`
Expected: 仍 FAIL（app.js 尚未适配 tooltip 的 dataType）—— 若 PASS 则说明 app.js 未被破坏，也算通过

- [ ] **Step 4: 浏览器确认页面可加载**

Run: `curl -s http://127.0.0.1:3000/ | grep -c 'id="fleetTrend"'`
Expected: `1`

---

## Task 5: app.js 计算层重写

**Files:**
- Modify: `fleet-ops/hawkui/web/app.js`

**Interfaces:**
- Produces：Task 4 列出的全部计算属性与函数

- [ ] **Step 1: 状态与常量**

新增常量：

```js
const STATUS_TONE = { up: 'ok', down: 'crit', crit: 'crit', warn: 'warn',
                      timeout: 'warn', noaccess: 'warn', skipped: 'idle', unknown: 'idle' };
const STATUS_SEVERITY = { down: 0, crit: 0, timeout: 1, noaccess: 1, warn: 2,
                          skipped: 3, unknown: 3, up: 4 };
const PROBLEM_STATUSES = new Set(['down', 'crit', 'warn', 'timeout', 'noaccess']);
const OBS_RESULT_TEXT = { success: '已采集', failure: '采集失败', failed: '采集失败',
                          timeout: '超时', skipped: '未采集', unknown: '未知' };
const TRANSPORT_TEXT = { tailnet: 'Tailnet', lan: 'LAN', ssh: 'SSH', local: '本机',
                         unknown: '未知通道' };
```

- [ ] **Step 2: 关键计算属性**

```js
// 需要关注：状态异常 或 服务端已判定的阈值越线（不自行二次判定）
const attention = computed(() => {
  const hit = new Set(customAlerts.value.map(a => a.host));
  return hosts.value
    .filter(h => PROBLEM_STATUSES.has(h.status) || hit.has(h.id))
    .slice()
    .sort((a, b) => (STATUS_SEVERITY[a.status] ?? 9) - (STATUS_SEVERITY[b.status] ?? 9)
                 || a.id.localeCompare(b.id));
});

// 观测链路 chip：8 段，明细字段不删
const obsChips = computed(() => { /* 见 Task 7 完整实现 */ });

// 分组：none | zone | tier
const groupedHosts = computed(() => { /* 见 Task 6 完整实现 */ });

// 阈值刻度：取该 metric 最先越线的阈值
const thresholdFor = metric => {
  const rules = (thresholds.value || []).filter(r => r.metric === metric && r.op === '>');
  if (!rules.length) return null;
  return rules.reduce((a, b) => (b.value < a.value ? b : a));
};
```

- [ ] **Step 3: URL 同步与深链**

```js
const readUrlState = () => {
  const q = new URLSearchParams(location.search);
  return { tab: q.get('tab'), host: q.get('host'), range: q.get('range'),
           focus: q.get('focus'), group: q.get('group') };
};
const syncUrl = () => {
  const q = new URLSearchParams();
  if (tab.value !== 'overview') q.set('tab', tab.value);
  if (filter.onlyProblems) q.set('focus', 'attention');
  if (group.value !== 'none') q.set('group', group.value);
  if (detail.value) q.set('host', detail.value.id);
  if (detailRange.value !== 24) q.set('range', String(detailRange.value));
  history.replaceState(null, '', q.toString() ? `?${q}` : location.pathname);
};
```

`onMounted` 里读取 URL 初值；`watch([tab, detail, group, () => filter.onlyProblems, detailRange], syncUrl)`。

- [ ] **Step 4: 保留 serviceHealth 轮询语义**（契约要求）

`loadServiceHealth` / `syncServiceHealthPolling` **原样保留**：AbortController + 10s 超时 + 30s interval + 仅 `tab==='overview'` 轮询 + 卸载 abort + 四态判定。

- [ ] **Step 5: 保留拓扑 tooltip 转义**（契约要求）

`renderTopo` 的 tooltip formatter 必须**保持 9 处 escapeHtml 覆盖与相同字段顺序**，且 `dataType !== 'node'` 时返回 `''`。若图表改用 scatter 之类，需同时接受 `'node'` 与该系列的实际 dataType，且**不得新增或减少 escapeHtml 次数**。

- [ ] **Step 6: 跑 node 合同测试**

Run: `cd ~/Project/fleet-ops && node --test tests/hawkui_naming.test.cjs && node --test tests/test_hawkui_service_health.mjs`
Expected: 全 PASS

---

## Task 6: 机器卡渲染与分组

**Files:**
- Modify: `fleet-ops/hawkui/web/app.js`（`groupedHosts` + 卡片渲染数据准备）
- Modify: `fleet-ops/hawkui/web/index.html`（机器卡结构）

**Interfaces:**
- Produces: `groupedHosts`、`groupOptions`、`statusOptions`、`hasFilter`、`resetFilter()`、`meterState(metric, value)`

- [ ] **Step 1: 分组实现**

```js
const groupOptions = [{ id: 'none', label: '无' }, { id: 'zone', label: '站点' }, { id: 'tier', label: '层级' }];
const statusOptions = computed(() => [
  { id: '', label: '全部', count: filteredHosts.value.length },
  { id: 'up', label: '在线', count: countBy('up') },
  { id: 'problem', label: '异常', count: hosts.value.filter(h => PROBLEM_STATUSES.has(h.status)).length },
  { id: 'idle', label: '未采集', count: hosts.value.filter(h => ['skipped', 'unknown'].includes(h.status)).length },
]);
```

`groupedHosts` 返回 `[{ key, label, hosts, problems }]`；`group==='none'` 时单组。

- [ ] **Step 2: 卡片结构（index.html）**

```
<article class="hostcard" :class="h.status" :data-host-id="h.id" @click="openHost(h)">
  <div class="hc-top">
    <span class="hc-state-dot" :class="h.status"></span>
    <span class="hc-name">{{ hostLabel(h) }}</span>
    <span class="pill" :class="statusPill(h.status)">{{ statusName(h.status) }}</span>
  </div>
  <div class="hc-meta">
    <span class="tier-chip">{{ h.tier }}</span>
    <span class="zone-chip" :style="{'--zc': zoneColor(h.zone)}">{{ zoneName(h.zone) }}</span>
    <span class="hc-role">{{ h.role || '—' }} · {{ h.os || '?' }}</span>
  </div>
  <div class="hc-meters">
    <div class="meter"><span class="meter-label">CPU</span>
      <div class="meter-track"><div class="meter-fill" :class="meterState('cpu_used_pct', h.cpu_used_pct)" :style="{width: pct(h.cpu_used_pct)}"></div>
        <span v-if="thresholdFor('cpu_used_pct')" class="meter-tick" :style="{left: pct(thresholdFor('cpu_used_pct').value)}"></span></div>
      <span class="meter-val" :class="meterState('cpu_used_pct', h.cpu_used_pct)">{{ fmt1(h.cpu_used_pct) }}%</span></div>
    <!-- 内存 / 磁盘 同构 -->
  </div>
  <div class="hc-foot">
    <span>负载 {{ fmt1(h.load_per_core) }}</span>
    <span>↓{{ fmtK(h.net_rx_kbps) }} ↑{{ fmtK(h.net_tx_kbps) }}</span>
    <span class="hc-age" :class="{stale: h.observation_age_s > 300}">{{ observationSummary(h) }}</span>
  </div>
  <div class="hc-id">ID {{ h.id }}</div>
</article>
```

- [ ] **Step 3: 故障强调（不得弱化）**

CSS 中 `.hostcard.down` / `.crit` **禁止使用 `opacity`**；改为左侧 4px 状态条 + 边框着色 + 顶部 pill。

- [ ] **Step 4: 目视验证**

Run: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=9000 --window-size=1600,1800 --screenshot=/tmp/hawk_v2_overview.png http://127.0.0.1:3000/`
Expected: 截图生成；首屏可见摘要条 + 需要关注区；机器卡信息分层清晰

---

## Task 7: 观测链路抽屉

**Files:**
- Modify: `fleet-ops/hawkui/web/app.js`（`obsChips` + 抽屉开关）
- Modify: `fleet-ops/hawkui/web/index.html`（`#obsDrawer`）

**Interfaces:**
- Produces: `obsChips`、`obsOpen`

- [ ] **Step 1: obsChips 实现**

8 段：服务健康 / 235H中枢 / 配置备份 / 监听对账 / 站点采样 / 单位应用健康 / 服务事件 / 事件账本。
每项 `{ name, state, tone, age, detail }`；`tone` 取 `ok/warn/crit/idle`；`state` 取四态文本。

- [ ] **Step 2: 抽屉内容**

8 段明细**逐条搬运**现有模板内容（`index.html` 旧 46-232 行），含：`endpoints[].checks/gateway_checks`、`role_health.roles.*`、`config_backup.hosts.*`、`listener_inventory.nodes.*`、`shadow_coverage.hosts.*`、`unit_service_health.hosts.*`、`service_incidents.counts/recent_events/source`。

- [ ] **Step 3: 交互**

Esc 关闭、点击遮罩关闭、`aria-modal="true"`、`role="dialog"`。

- [ ] **Step 4: 验证字段未丢**

Run: `cd ~/Project/fleet-ops && node -e "
const fs=require('fs');const h=fs.readFileSync('hawkui/web/index.html','utf8');
const need=['gateway_checks','service_health-row','CONFIG_BACKUP_HOSTS','SHADOW_PAIR_STATES','UNIT_SERVICE_NAMES','recent_events','listenerNodes','shadowHosts','unitServiceHealth'];
const miss=need.filter(k=>!h.includes(k));
console.log(miss.length?'MISSING: '+miss.join(','):'ALL PRESENT');
"`
Expected: `ALL PRESENT`

---

## Task 8: 拓扑重做

**Files:**
- Modify: `fleet-ops/hawkui/web/app.js`（`renderTopo` + 径向坐标计算 + 图例 + inspector）
- Modify: `fleet-ops/hawkui/web/index.html`（图例 + inspector 容器）

**Interfaces:**
- Produces: `topoSelected`、`selectTopoNode(node)`、`topoZones`（改为带计数的对象数组）

- [ ] **Step 1: 确定性径向坐标**

```js
const ZONE_RING = { home: 0.30, lab: 0.56, cloud: 0.80, mobile: 0.96, unmanaged: 1.0 };
function radialLayout(nodes, hubId) {
  const byZone = new Map();
  for (const n of nodes) {
    if (n.id === hubId) continue;
    const z = byZone.has(n.zone) ? n.zone : (byZone.has('unmanaged') ? 'unmanaged' : n.zone);
    if (!byZone.has(z)) byZone.set(z, []);
    byZone.get(z).push(n);
  }
  const order = ['home', 'lab', 'cloud', 'mobile', 'unmanaged'].filter(z => byZone.has(z));
  const pos = new Map();
  pos.set(hubId, { x: 0, y: 0 });
  order.forEach((zone, zi) => {
    const list = byZone.get(zone);
    const radius = ZONE_RING[zone] ?? 1.0;
    const offset = zi * 0.37;
    list.forEach((n, i) => {
      const angle = offset + (i / list.length) * Math.PI * 2;
      pos.set(n.id, { x: Math.cos(angle) * radius, y: Math.sin(angle) * radius });
    });
  });
  return pos;
}
```

ECharts 侧使用 `graph` series + `coordinateSystem: 'cartesian2d'` + 隐藏 `xAxis/yAxis`（`min:-1.08, max:1.08, show:false`）+ `layout: 'none'` + 节点 `x/y` 取上表。

- [ ] **Step 2: 连线与节点样式**

- direct：`{ color: '#2b3a52', width: 1.6 }`；relay：`{ color: '#3a4a66', width: 1.2, type: 'dashed' }`；hub 出边：`{ color: '#58a6ff', width: 2.4 }`
- 节点 `symbolSize` 按 tier：T0 46 / T1 34 / T2 24 / 其他 18
- hub `symbol: 'roundRect'`、`symbolSize: [72, 34]`、`itemStyle.borderWidth: 3`、`shadowBlur: 18`
- 状态用 `itemStyle.borderColor` + `borderWidth: 3`；未纳管节点填充 `#2b3a52`
- `label: { show: true, fontSize: 11, color: '#b9c7da', position: 'bottom', distance: 6 }`

- [ ] **Step 3: 图例与 inspector**

- 图例：zone 色点 + `zoneName` + 台数（如「实验网 22」）
- 点击节点 → `topoSelected = node` → 右侧 `.topo-inspector` 显示：名称 / 访问名 / 稳定 ID / zone / tier / role / 状态 / 新鲜度 / 来源 / 流量 + 「打开详情」按钮（`openHost`）

- [ ] **Step 4: 保持 tooltip 契约**

tooltip formatter 字段与 escapeHtml 次数**不得变**；`dataType` 判定需同时接受 graph 的 `'node'`。

- [ ] **Step 5: 截图验证拓扑**

Run: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=9000 --window-size=1600,1000 --screenshot=/tmp/hawk_v2_topo.png "http://127.0.0.1:3000/?tab=topology"`
Expected: 节点呈环形分布、连线可见、无标签裁切

---

## Task 9: 管理页重做

**Files:**
- Modify: `fleet-ops/hawkui/web/index.html`（三段式）
- Modify: `fleet-ops/hawkui/web/app.js`（告警分组）

**Interfaces:**
- Produces: `alertGroups`（按 severity 分组）、`execEnabled`（来自 `/api/exec/preview` 的 enabled 字段）

- [ ] **Step 1: 三段式结构**

1. **危险操作** `.admin-card.danger-zone`：左侧 3px 红条 + 「危险操作」badge + 三层授权说明 + `exec.enabled` 真实状态徽章
2. **告警操作**：按 severity 分组（crit 段在前），每条 `host` 为主标题、`check` 为副标题、次数徽章、右侧按钮；顶部搜索 + 「仅 crit」
3. **告警阈值配置**：列宽固定、输入对齐、显示「当前 N 台越线」

- [ ] **Step 2: 告警分组实现**

```js
const alertGroups = computed(() => {
  const groups = { crit: [], warn: [] };
  for (const a of firingAlerts.value) (groups[a.severity === 'crit' ? 'crit' : 'warn'] ||= []).push(a);
  return [
    { id: 'crit', label: '严重', items: groups.crit },
    { id: 'warn', label: '警告', items: groups.warn },
  ].filter(g => g.items.length);
});
```

`firingAlerts` 现有映射需补 `severity` 字段（来自 `v.severity`）。

- [ ] **Step 3: 截图验证**

Run: `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=9000 --window-size=1600,1100 --screenshot=/tmp/hawk_v2_admin.png "http://127.0.0.1:3000/?tab=admin"`
Expected: 三段清晰、无大面积空白、告警按严重度分组

---

## Task 10: 详情模态重做

**Files:**
- Modify: `fleet-ops/hawkui/web/index.html`（`#hostDetail`）
- Modify: `fleet-ops/hawkui/web/app.js`（`detailRange`、导航、阈值上下文）

**Interfaces:**
- Produces: `detailRange`（6/24/168 小时）、`detailHostNav(delta)`、`detailKpis`（带阈值上下文）

- [ ] **Step 1: 身份与来源行**

```
home-mac-01 · ID control-01 · ssh mini
观察 16:12:03（88s 前）· 来源 unit-mac-03 / Tailnet · 结果 已采集 · 沿用旧样本 · 失败原因：—
```

`observationSummary(h)` 与 `observationDetail(h)` 两个函数分别供卡片与详情使用，**不得丢字段**。

- [ ] **Step 2: KPI 带阈值上下文**

每个 KPI 显示：值 + 标签 + 阈值提示（`阈值 80 · 越线` / `阈值 90 · 正常` / 无阈值则 `—`）；探测延迟 >5000ms 追加「慢」提示。

- [ ] **Step 3: 图表 range 选择**

`detailRange` 取 6 / 24 / 168；`drawDetailCharts` 用 `hours=detailRange` 请求 `/api/history`；CPU/MEM/LOAD 画阈值虚线（`markLine`）；NET 双轴。

- [ ] **Step 4: 导航**

`detailHostNav(delta)` 在 `hosts` 数组内前后移动；`←` / `→` 按钮 + Esc 关闭。

- [ ] **Step 5: 验证历史实际含 tx**

Run: `curl -s 'http://127.0.0.1:3000/api/history?host=control-01&hours=24' | python3 -c "
import sys,json;d=json.load(sys.stdin)
print('tx non-null:', sum(1 for v in d.get('net_tx_kbps',[]) if v is not None))
print('rx non-null:', sum(1 for v in d.get('net_rx_kbps',[]) if v is not None))"
Expected: 若 `tx non-null` 为 0 → UI 必须显示「上传历史未采集」而不是空轴

---

## Task 11: 舰队趋势图接入

**Files:**
- Modify: `fleet-ops/hawkui/web/app.js`
- Modify: `fleet-ops/hawkui/web/index.html`

**Interfaces:**
- Consumes: `GET /api/fleet/trend?hours=24`
- Produces: `fleetTrend`、`fleetTrendState`

- [ ] **Step 1: 拉取与渲染**

进入总览时拉一次（60s 缓存由服务端负责），ECharts 折线：CPU p50/p95、内存 p50/p95、采样台数。**不含磁盘**（`unavailable_metrics` 声明），UI 明示「磁盘无历史样本」。

- [ ] **Step 2: 优雅降级**

请求失败 → 隐藏趋势区并显示「舰队趋势不可用」，**不影响主视图**。

---

## Task 12: 验收

- [ ] **Step 1: 全量测试**

```bash
cd ~/Project/fleet-ops
uv run --python 3.12 python -m unittest discover -s tests -v
node --test tests/hawkui_naming.test.cjs
node --test tests/test_hawkui_service_health.mjs
```

Expected: 新增与既有 hawkui 合同全 PASS。若 `make test` 有失败，**必须区分是否由本轮改动引起**（仓内已有他人未提交改动：`config/heartbeats.toml`、`config/schedule.toml`、`inventory/hosts.toml`、`tools/collect.py`、`tools/cycle.sh`、`tools/daily_report.py`、`tools/schedule_check.py`、`tests/test_drift_schedule.py`、`tests/test_collect_probe.py`）。

- [ ] **Step 2: 四界面截图对比**

```bash
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=9000 \
  --window-size=1600,2000 --screenshot=/tmp/hawk_v2_overview.png http://127.0.0.1:3000/
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=9000 \
  --window-size=1600,1000 --screenshot=/tmp/hawk_v2_topo.png "http://127.0.0.1:3000/?tab=topology"
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=9000 \
  --window-size=1600,1100 --screenshot=/tmp/hawk_v2_admin.png "http://127.0.0.1:3000/?tab=admin"
"$CHROME" --headless=new --disable-gpu --hide-scrollbars --virtual-time-budget=12000 \
  --window-size=1600,1100 --screenshot=/tmp/hawk_v2_detail.png "http://127.0.0.1:3000/?host=control-01"
```

Expected: 四张截图均生成且无布局塌陷、无标签裁切、无文字溢出

- [ ] **Step 3: 功能走查**

逐项人工核对：36 台全渲染 / 仅看异常 / 分组（无·站点·层级）/ 搜索 / 状态分段 / 观测抽屉展开与字段完整 / 拓扑点选与「打开详情」/ 管理页 exec 预览与白名单反馈 / 阈值保存 / 深链 `?tab=` `?host=` `?range=` `?focus=` `?group=`

- [ ] **Step 4: 更新 README**

在 `fleet-ops/hawkui/README.md` 的「页面」表与「API 文档」节补充新端点 `/api/fleet/trend` 与新界面结构说明。

- [ ] **Step 5: 报告**

输出「修复 + 原理 + 验证证据」三段式报告，含改动文件清单、测试结果、截图路径、**未验证项**（如集群浏览器兼容性）。
