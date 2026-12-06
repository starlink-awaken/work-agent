# HawkUI-Fleet 面板全面优化设计

- 日期：2026-12-03
- 目标：`http://127.0.0.1:3000`（`~/Project/fleet-ops/hawkui`）的 UI 内容展示与样式全面重做
- 范围：前端重做（`hawkui/web/*`）+ 1 个只读聚合端点（`hawkui/server.py`）
- 决策（用户已确认）：前端重做 + 只读聚合 API ／ 深色现代化 ／ 机器墙优先

---

## 0. 现状诊断（证据）

改造前四个界面均已实截图核对。问题分三类：

### 0.1 样式层：没有体系

| # | 问题 | 证据 |
|---|---|---|
| S1 | 字号全面缩水，正文落在 10.5–12px | `web/style.css:113`（badge 10.5px）、`:214`（observation-meta 11px）、`:130`（meter val 11px）；根字号 14px |
| S2 | 颜色语义三义混用 | blue 同时＝zone chip(`:115`)/CPU 条(`:127`)/连接正常点(`:34`)；violet 同时＝tier(`:114`)/内存条；amber 同时＝warn/负载曲线(`web/app.js:281`) |
| S3 | 故障被视觉弱化 | `.hostcard.down { opacity: .75 }`（`style.css:107`）——机器越坏越淡；29 台正常机只有一条 3px 绿左边框 |
| S4 | 指标条无阈值刻度，且与配置的阈值表是两套标准 | bar 高 6px(`style.css:125`)；颜色判据 `lvl()` 硬编码 80/90(`app.js:18`)，而阈值来自 `config.json` 的 `thresholds` |
| S5 | 间距四套并存，无节奏 | statcard `14/18`、hostcard `13/15`、service-health `10/14`、admin-card `18/20` |
| S6 | 顶栏留白浪费 + 开发口径文案 | `.tabs { flex:1 }`(`style.css:24`) 把 3 个 tab 顶到中间；右侧「文件更新 88s 前」是内部口径 |

### 0.2 内容层：信息架构压过了真正要看的机器

| # | 问题 | 证据 |
|---|---|---|
| C1 | 7 个观测面板吃光首屏 | `web/index.html:46-232`（服务健康/235H中枢/配置备份/监听对账/站点采样/单位应用健康/服务事件）。实截图占首屏约 55% 高度，36 台机器一张都看不到 |
| C2 | 卡片信息噪音，10 类信息同权重平铺 | `index.html:253-276`：role/OS/状态点/节点类型/2 行采集元数据/机器名+稳定 ID/3 指标/4 个 foot 值 |
| C3 | 开发者字段混进运营视图 | `ID {{ h.id }}`、`latast`、原始枚举 `success` 直接进卡片 |
| C4 | 告警被埋在网格中段 | 实测 36 台：`up 29 / down 2 / crit 2 / warn 1 / noaccess 1 / skipped 1` —— 5 台有问题的机器无聚合入口 |
| C5 | 筛选条是 25 个文字按钮 | Tier 3 + Zone 4 + 状态 9 + 节点类型 8，无计数、无重置、无排序 |
| C6 | 拓扑不可读 | force 布局散成无结构漂浮物，底部 40% 空白、左侧标签被裁切；连线 `#334155/1.2px` 在 `#111a2c` 底上几乎不可见(`app.js:322`)；hub 无中心感；10px 标签压住节点 |
| C7 | 管理页失衡 | `grid-template-columns:1fr 1fr` + `align-items:start`(`style.css:143-144`) → 左栏「远程执行」卡下 60% 全空；右栏 15 条裸等宽键名；破坏性操作与只读配置平级 |
| C8 | 详情模态失真 | 探测延迟 9018ms/21583ms 显示为普通白字(`index.html:382`)；网络显示成「↓— ↑—」(`:379`)；24h 硬编码(`app.js:258`)；**最抢眼的是一条完全正常的 0.1 负载琥珀曲线** |

### 0.3 数据层：可用字段与硬约束

实测 `~/.local/state/fleet-ops/history.jsonl`：

- 143 行 / 覆盖 13.1 小时；采集间隔中位数 326s（约 5 分钟），最小 6s（手动补采），最大 2997s（断档）
- 33 台机器有样本；字段只有 `cpu_used_pct` / `mem_used_pct` / `load_per_core` / `net_rx_kbps`（+ 若干失败计数）
- **无 `disk_used_pct`、无 `net_tx_kbps`** → 舰队趋势必须只做 CPU/内存/负载/下载，UI 明示「磁盘无历史样本」，不得假装有

---

## 1. 不可违反的不变量

1. **只读**：`fleet-ops` 产物只读；面板永不写 `state.json` / `history.jsonl` / `alerts.json`。新增端点只读。
2. **观测语义不丢**：新鲜度（state/age）、来源（collector/transport）、结果（result）、失败原因（reason）必须显式呈现；计划关机 / 暂时失联 / 服务未就绪 / 真实故障分别呈现。
3. **契约测试不破**：
   - `fleet-ops/tests/test_hawkui_naming.py:67-73` —— `index.html` 必须保留 `:value="h.id">{{ hostLabel(h) }}`、`{{ hostLabel(detail) }}`、`{{ hostLabel(h) }}`、`ID {{ h.id }}`
   - `fleet-ops/tests/hawkui_naming.test.cjs` —— 拓扑 tooltip 的 9 处 `escapeHtml` 覆盖 + edge formatter 返回空串
   - `fleet-ops/tests/test_hawkui_service_health.mjs` —— 总览轮询语义（立即轮询 / 不并发 / 仅总览轮询 / 回总览刷新 / 卸载 abort / FRESH·STALE·UNAVAILABLE·DISABLED 四态）
4. **零构建**：vendor 本地化 `vue.global.prod.js` + `echarts.min.js`；不引 CDN、不引构建链、不加 Python 依赖（`pyproject.toml` 仅 aiohttp）。

---

## 2. 设计令牌

### 2.1 中性色阶（背景/表面/边框/文字）

```
--bg:        #080c14   页面底
--surface:   #10161f   卡片
--surface-2: #161e2b   卡内行/嵌层
--surface-3: #1d2736   悬浮/输入
--border:    #232e40
--border-2:  #31405a   强边框/分隔线
--ink:       #e8eef7   主文字
--ink-2:     #b9c7da   次文字
--ink-3:     #7e8ea6   弱文字/标签
```

对比度：`ink-3` on `surface` ≈ 5.6:1（AA 通过），`ink-2` ≈ 9:1，`ink` ≈ 14:1。

### 2.2 语义色与分类色彻底解耦

这是本次改版的核心原则：**一个颜色只有一种含义**。

- **状态色（只表达状态，永不他用）**：`--ok #3ecf8e` / `--warn #f0b429` / `--crit #f2555a` / `--idle #64748b`（未采集/跳过）
- **维度色（只表达分组与图表系列，永不表示状态）**：zone `home=teal #2dd4bf`、`lab=violet #a78bfa`、`cloud=sky #38bdf8`、`mobile=rose #fb7185`、`unmanaged=slate #64748b`；图表系列 `cpu=sky`、`mem=violet`、`disk=rose`、`load=teal`、`net_rx=#60a5fa`、`net_tx=#f472b6`
- **指标条不再按指标着色**：统一按「阈值状态」着色（正常=中性蓝、越线=warn/crit），刻度线用真实配置阈值 → 条与阈值表自洽（修 S4）

### 2.3 字号阶（硬下限）

```
--fs-11: 11px   仅等宽技术标识（稳定 ID、时间戳）
--fs-12: 12px   徽章 / 图表轴标 / 次要说明
--fs-13: 13px   正文 / 控件文字
--fs-14: 14px   小标题 / 卡片元信息
--fs-16: 16px   卡片标题
--fs-20: 20px   KPI 数值 / 区块标题
--fs-28: 28px   页面级 KPI
```

规则：正文 ≥13px；徽章 ≥12px；11px 只许等宽标识。

### 2.4 间距 / 圆角

- 间距：4 / 8 / 12 / 16 / 24 / 32 / 40（消灭 S5 的四套并存）
- 圆角：6（chip） / 10（控件） / 14（卡片） / 18（模态）

---

## 3. 布局骨架

- 顶栏 64px sticky：品牌（左）→ 全局健康摘要 chip（中，紧邻品牌）→ tab 导航 → 右侧 WS 状态与新鲜度
  - 摘要 chip 化：`● 29/36 在线` `▲ 5 待处理` `◷ 采样 3m 前`（修 S6）
- 页面容器 `max-width: 1560px; padding: 24px`
- 12 列 CSS grid，卡片以 span 定位

---

## 4. 总览页新骨架（机器墙优先）

```
┌ 舰队摘要条 ────────────────────────────────────────────────┐
│ 在线 29/36 (81%) │ 不可达 2 │ 越阈值 3 │ 采集 3m 前 │ T0 6 │ 站点 4 │
└────────────────────────────────────────────────────────────┘
┌ 需要关注（5 台，横向大卡片，严重度排序） ────────────────────┐
│ [严重] 单位虚拟化宿主 04 · 285H    CPU 89% > 80  越线       │
│ [不可达] 云端 VPS 05 · aliy        无法连接 · 23m 未采集     │
└────────────────────────────────────────────────────────────┘
┌ 舰队 24h 趋势（迷你图，可展开） ───────────────────────────┐
│ CPU p50/p95 · 内存 p50/p95 · 在线台数                        │
└────────────────────────────────────────────────────────────┘
┌ 观测链路状态条（8 段 chip，点开右侧抽屉看明细） ─────────────┐
│ 服务健康 FRESH │ 235H中枢 FRESH │ 配置备份 PASS │ 监听对账 … │
└────────────────────────────────────────────────────────────┘
┌ 工具条：[仅看异常] [分组 zone|tier|无] [搜索] [重置] ────────┐
┌ 机器墙：按 zone 分组，每组头显示 该组 n 台 / 异常 n ─────────┐
```

**「需要关注」的判定**：`status ∈ {down, crit, warn, timeout, noaccess}` 或命中任一配置阈值 → 进入关注区，默认按严重度排序。

---

## 5. 机器卡新结构

```
┌──────────────────────────────────────────────┐
│ ● 单位虚拟化宿主 04            T1  实验网      │  状态点+名称(16/600)+chip
│ hypervisor · Linux · unit-hv-04              │  元信息一行(13px)
│ ┌──────────────────────────────────────────┐ │
│ │ CPU  ▓▓▓▓▓▓▓▓░░░  89.0%   ⚠ 越线 阈值80 │ │  阈值刻度线
│ │ 内存 ▓▓▓░░░░░░░░  34.0%                 │ │
│ │ 磁盘 ▓▓▓▓▓▓▓▓░░  78.0%                 │ │
│ └──────────────────────────────────────────┘ │
│ 负载 0.4 · ↓12K ↑3K · 样本 88s 前             │
│ ID unit-hv-04                                │  契约字符串，等宽 11px
└──────────────────────────────────────────────┘
```

要点：

- **「越线」判定归属服务端**：前端**不自行推断**越线，直接复用快照里已有的 `custom_alerts`（服务端已含 `for_minutes` 持续语义）与主机 `breaches`。指标条上的阈值刻度只用 `thresholds` 配置值画刻度线，**不二次判定**，避免客户端/服务端两套标准（呼应 §1 不变量 2 与仓库的 SSOT 原则）
- 故障机**不再弱化**：左侧 4px 状态条 + 边框着色 + 顶部「不可达 / 越线」pill（修 S3）
- 越线指标行右侧显示「⚠ 越线 阈值 N」，阈值取自 `config.json`（修 S4）
- 删除 `latast` / `success` / `结果` 原始枚举 → 映射中文（已采集 / 沿用旧样本 / 来源不可达）（修 C3）
- 稳定 ID 保留但降级为等宽次要行（修 C2 + 满足契约）

---

## 6. 观测链路：7 面板 → 1 条状态带 + 右侧抽屉

- **折叠态**：8 个状态 chip，由现有 7 个 section 派生 —— 服务健康 / 235H中枢 / 配置备份 / 监听对账 / 站点采样 / 单位应用健康 / 服务事件 / 事件账本（后两者同属 `service_incidents` section，分别取 `counts` 与 `ledger_status`），每个显示状态字 + 关键数字 + 新鲜度
- **展开态**：右侧抽屉（宽 520px），**原有明细行与字段一个不删**（不变量 2），每段标题带状态色
- 抽屉支持 Esc 关闭、键盘可达

---

## 7. 拓扑重构

- **弃用 force 布局 → 确定性径向布局**：hub 在中心，zone 为同心环（home 内环 → lab → cloud → mobile），同环节点均分。ECharts `graph` 用 `layout:'none'` + 预计算 x/y（修 C6）
- **连线可见**：direct `#2b3a52` 1.4px；relay `#3a4a66` 1px 虚线；hub 出边 `#58a6ff` 2px
- **节点**：按 tier 定尺寸；hub 用 `roundRect` + 外发光；状态用角标而非整圈边框（避免与 zone 填充色打架）
- **标签**：始终显示，11px，`position:'bottom'` + distance 6，不压节点，不裁切
- **图例**：zone 色 + 台数（如「实验网 22」）
- **Inspector**：点击节点右侧滑出，显示与单机详情一致的信息 + 「打开详情」
- 容器高 `min(72vh, 760px)`，附缩放/复位控件

---

## 8. 管理页重构

改为三段式纵向（危险 → 处置 → 配置），最大宽度 1080px：

1. **远程命令执行**（危险）：左侧 3px 红条 + 「危险操作」badge + 三层授权说明；显示当前 `exec.enabled` 真实状态
2. **告警操作**：按 severity 分组（crit 段在前），每条以 host 为主、check 为次，带计数徽章；顶部加搜索 + 「仅 crit」筛选（修 C7）
3. **告警阈值配置**：固定列宽对齐，并提示「当前有 N 台越线」

---

## 9. 详情模态重构

- 宽 `min(1240px)`；头部：状态 pill + 名称 + tier/zone/role + 「←/→ 切换机器」
- **身份与来源行**：`access_name · 稳定 ID · ssh_alias · 观察时间 + 新鲜度 + 来源(collector/transport) + 结果 + 沿用标记 + 失败原因(reason)`（不变量 2 的落点）
- KPI 3×3，每项带**阈值上下文**（「阈值 80 · 越线」）；探测延迟 >5000ms 提示「慢」（修 C8）
- 图表区：range 选择 6h / 24h / 7d；CPU/MEM/LOAD 画阈值虚线；NET 双轴（rx / tx）
- 底部：节点类型 chip、v6 信息、「在拓扑中定位」

---

## 10. 新增只读聚合 API

`GET /api/fleet/trend?hours=24`（复用 `server.py:117` 已有的 `read_history(hours)`）

```jsonc
{
  "type": "fleet_trend",
  "hours": 24,
  "ts": [1796240611, ...],
  "cpu": { "p50": [...], "p95": [...], "max": [...] },
  "mem": { "p50": [...], "p95": [...], "max": [...] },
  "load": { "p50": [...], "p95": [...], "max": [...] },
  "net_rx_kbps": { "p50": [...], "max": [...] },
  "online_count": [...],
  "hosts_sampled": [...],
  "worst": [{ "id": "unit-hv-04", "metric": "cpu_used_pct", "value": 89.0, "ts": 1796287000 }]
}
```

- 只读，不写任何状态文件；60s 内存缓存（复用 `_topo_cache` 同款模式）
- **不含 disk / net_tx**（历史文件无此字段）→ UI 明示「磁盘无历史样本」

---

## 11. 深链与 URL 同步

保留本次临时加入的 `?tab=` / `?host=`，扩展为：

- `?tab=overview|topology|admin`
- `?host=<稳定ID>` → 打开单机详情
- `?range=6h|24h|7d` → 详情图表区间
- `?focus=attention` → 总览仅看异常

切 tab / 开机器 → `history.replaceState` 同步 query，刷新后位置不丢。

---

## 12. 无障碍与性能

- 状态用「颜色 + 文字/形状」双编码，不只靠颜色
- `:focus-visible` 焦点环；卡片 Enter 打开、抽屉 Esc 关闭
- `prefers-reduced-motion` 降级动效
- 页面隐藏（`visibilitychange`）暂停轮询；图表容器 resize 监听

---

## 13. 契约与测试计划

**保持不动（既有契约）**：`tests/test_hawkui_naming.py`、`tests/hawkui_naming.test.cjs`、`tests/test_hawkui_service_health.mjs` —— 改造后必须全绿。

**新增**：

- `fleet-ops/tests/test_hawkui_fleet_trend.py`
  - 聚合正确性：p50/p95/max 计算、缺值不计入分母、空窗口返回空数组、窗口裁剪正确
  - **只读断言**：调用前后 `history.jsonl` 的 mtime 与 size 不变
- `fleet-ops/tests/test_hawkui_ui_contract.py`
  - 前端结构合同：关键锚点存在（`data-host-id`、`data-node-type`、新的 `data-*`）、字号下限 ≥12px、状态色与维度色不混用（静态查 CSS 变量使用）、阈值刻度元素存在

---

## 14. 验收口径

1. **视觉**：总览 / 拓扑 / 管理 / 单机详情 四界面改造前后截图对比
2. **功能**：36 台全渲染、筛选/排序/分组/搜索、仅看异常、深链、单机区间切换、拓扑点选与管理页三条链路（exec / notify / thresholds）不回退
3. **契约**：既有 3 个 hawkui 合同测试全绿
4. **新增**：fleet trend 与 UI 合同测试全绿
5. **仓库**：`make test` 全绿（若因仓内他人未提交改动出现无关失败，需在报告中区分归属，不混入本轮结论）

---

## 15. 交付与边界

- 代码改动**只落** `~/Project/fleet-ops/hawkui/`（`web/index.html`、`web/style.css`、`web/app.js`、`server.py`）+ `fleet-ops/tests/` 新增测试
- `fleet-ops` 仓内已有他人未提交改动（`config/`、`inventory/`、`tools/` 等）→ 本轮**不触碰、不回退**
- 设计文档与实施计划留在 `work-agent/docs/superpowers/`（规划侧），不塞进 fleet-ops 真源仓
- 不提交 git（用户未要求）；改动就地生效于 `http://127.0.0.1:3000`
