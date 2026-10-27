# opt-in 门禁面清单

⚠ **这份清单回答一个问题**：⚠ **探针自己有多少个「门禁面」，而日常巡检看得到几个？**

⚠⚠⚥⚠▣ **实测（2026-10-27 · 两台机 · `measured_from 2026-10-27`）** ——

| | mini | MBP |
|---|---|---|
| ⚠ **唯一面**（探针 × 旗标） | **41** | **41** |
| ⚠ **调用组合**（含 `--mode` 变体） | **49** | **49** |
| ⚠ **非零面** | **19** | **19** |
| ⚠ **其中：真红**（exit ≥ 2） | **19** | **15** |
| ⚠ **其中：没跑起来**（exit 1） | **0** | **4** |
| ⚠ **两机都红的面** | ⚠ **14** | ⚠ **14** |
| ⚠ **两机判定不一致的面** | ⚠ **4** | ⚠ **4** |
| ⚠ **日常巡检实际调用的门禁面** | ⚠ **0** | ⚠ **0** |

⚠⚠⚥⚠▣⚠▣ **⇒ 结论（这是本清单存在的理由）** ——
⚠ **「漂 0」那个绿灯，覆盖的是【声明 vs 实测】那一层**（⚠ 由 `scripts/declaration_drift_sweep.py` **自己**算）
⇒ ⇒ ⚠ **⇒ 而探针自己的 41 个门禁面（⚠ 41 个唯一面 · 49 个调用组合），巡检器【一个都没调用】**
（⚠ **实测：巡检器跑的是 `[探针, --json]` —— ⚠ 没有任何 `--fail-on-*`**）
⇒ ⇒ ⚠⚠⚥ **⇒ 于是 14 个「两机都红」的面，一直是静默的** ⇒ ⇒ ⚠ **没人看见它们红**
⇒ ⇒ ⚠ **⇒ 而 MBP 上还有 4 个面压根没跑起来**（⚠ `kems` 根目录不存在）⇒ ⇒ ⚠ **⇒ 「没跑起来」不等于「红」，也不等于「绿」**

## 怎么复跑（只读 · 串行 · 有界）

```sh
python3 scripts/opt_in_faces.py             # ⚠ 逐面跑一遍（⚠ 串行 ⇒ 不制造假红）
python3 scripts/opt_in_faces.py --list-only  # ⚠ 只列面（快）
```

⚠ **两台机各自跑** —— ⚠ **面是机器相对的**（⚠ 挂载 / 配置 / 探针能不能起来，三者都因机而异）。

⚠ **`--mode` 变体不是新面** —— ⚠ **它只是同一条面的另一种调用**（⚠ 例如 `--mode offline --fail-on-config-drift`）
⇒ ⇒ ⚠ **所以下表按【探针 × 旗标】唯一化**，⚠ **41 行**。
⚠⚠⚥ **⚠ 「调用组合 49」与「唯一面 41」是两个数** —— ⚠ **前者含 8 条 `--mode` 变体**
⇒ ⇒ ⚠ **⇒ 面是 41 个，不是 49 个**（⚠ 之前那版把两个数混成了一个 ⇒ ⇒ **§5.102 的老毛病**）

## 逐面清单

⚠ **「归类」列的读法**：⚠ **绿** ＝ 两机都 exit 0；⚠ **⚠** ＝ 有问题；
⚠ **已登记 #xx** ＝ 早就知道、在 `tasks/USER-ACTIONS.md` 里；⚠ **新发现** ＝ 这一波第一次看见。

⚠⚠⚥ **⚠ mini / MBP 两列写的是【退出码】，不是「红不红」** —— ⚠ **退出码的含义逐探针不同**
⇒ ⇒ ⚠ **⇒ 判「红不红」必须查下面的「退出码语义」小节**（⚠ **同一个码在不同探针里意思不一样**）
⇒ ⇒ ⚠ **⇒ exit 1 ＝ 探针自己没跑起来**（⚠ **不是红，也不是绿**）

| 探针 | 面 | mini | MBP | 归类 |
|---|---|---:|---:|---|
| `agent_cell_probe` | `--fail-on-declaration-drift` | 0 | 0 | 绿 |
| `agent_cell_probe` | `--fail-on-path-divergence` | 0 | 5 | ⚠⚠⚥ **两机不一致** ⇒ MBP 跨机路径分歧 |
| `agent_cell_probe` | `--fail-on-stale` | 0 | 0 | 绿 |
| `agent_cell_probe` | `--fail-on-unreadable` | 3 | 0 | ⚠⚠⚥ **两机不一致** ⇒ mini 的 `agent_cells` / `persistent_roles` 读不到 |
| `bot_dispatch_probe` | `--fail-on-declaration-drift` | 0 | 0 | 绿 |
| `bot_dispatch_probe` | `--fail-on-identity-mismatch` | 0 | 0 | 绿 |
| `bot_dispatch_probe` | `--fail-on-registry-drift` | 0 | 0 | 绿 |
| `bot_dispatch_probe` | `--fail-on-unwired-dispatch` | 9 | 9 | ⚠ **两机都红** ⇒ 已登记 **#32**（派工链缺目标与身份） |
| `bot_dispatch_probe` | `--fail-on-worker-down` | 0 | 0 | 绿 |
| `card_records_probe` | `--fail-on-broken-receipt` | 6 | 6 | ⚠ **两机都红** ⇒ 已登记 **#20**（回执链断） |
| `card_records_probe` | `--fail-on-declaration-drift` | 0 | 0 | 绿 |
| `card_records_probe` | `--fail-on-empty-review` | 0 | 0 | 绿 |
| `card_records_probe` | `--fail-on-no-scheduler` | 4 | 4 | ⚠ **两机都红** ⇒ 已登记 **#18**（产出链两侧无调度） |
| `card_records_probe` | `--fail-on-ssot-divergence` | 2 | 2 | ⚠ **两机都红** ⇒ 已登记 **#18**（SSOT 分叉） |
| `card_records_probe` | `--fail-on-stale` | 3 | 3 | ⚠ **两机都红** ⇒ 已登记 **#18**（可见记录停更还在继续） |
| `card_records_probe` | `--fail-on-undecidable` | 0 | 0 | 绿 |
| `compute_capability_probe` | `--fail-on-coverage-gap` | 4 | 4 | ⚠ **两机都红** ⇒ 已登记（§4.4 已知覆盖缺口） |
| `compute_capability_probe` | `--fail-on-declaration-drift` | 0 | 0 | 绿 |
| `compute_capability_probe` | `--fail-on-registry-drift` | 0 | 0 | 绿 |
| `curation_candidates_probe` | `--fail-on-no-fuel` | 4 | 4 | ⚠ **两机都红** ⇒ 已登记（主环无燃料） |
| `curation_candidates_probe` | `--fail-on-self-reference` | 0 | 0 | 绿 |
| `curation_candidates_probe` | `--fail-on-unit-exposure` | 2 | 2 | ⚠ **两机都红** ⇒ 已登记（单位域暴露） |
| `goal_vision_probe` | `--fail-on-claim-drift` | 5 | 5 | ⚠ **两机都红** ⇒ 已登记（§5.9：10 个引用路径缺 2 个） |
| `goal_vision_probe` | `--fail-on-declaration-drift` | 0 | 0 | 绿 |
| `goal_vision_probe` | `--fail-on-ledger-drift` | 3 | 3 | ⚠ **两机都红** ⇒ **新发现**：蓝图台账声明 0 样本 · 实测 1 样本 ⇒ 已登记 **#62** |
| `goal_vision_probe` | `--fail-on-meter-drift` | 4 | 4 | ⚠ **两机都红** ⇒ 已登记（三件事 ③） |
| `goal_vision_probe` | `--fail-on-vision-drift` | 0 | 0 | 绿 |
| `home_domain_probe` | `--fail-on-declaration-drift` | 0 | 0 | 绿 |
| `home_domain_probe` | `--fail-on-unwired` | 2 | 2 | ⚠ **两机都红** ⇒ 已登记 **#34**（家庭域） |
| `kems_pipeline_probe` | `--fail-on-declaration-drift` | 0 | 1 | ⚠⚠⚥ **两机不一致** |
| `kems_pipeline_probe` | `--fail-on-gate-alert` | 3 | 1 | ⚠ **两机都非零**（⚠ 但含「没跑起来」） ⇒ mini 侧 11 个 gate 告警域 |
| `kems_pipeline_probe` | `--fail-on-stale` | 2 | 1 | ⚠ **两机都非零**（⚠ 但含「没跑起来」） ⇒ mini 侧管道快照 `asof 2026-10-09` ⇒ 停更 18 天 |
| `kems_pipeline_probe` | `--fail-on-stale-control` | 4 | 1 | ⚠ **两机都非零**（⚠ 但含「没跑起来」） ⇒ mini 侧 12 个控制面停更域 |
| `memory_layer_probe` | `--fail-on-declaration-drift` | 0 | 0 | 绿 |
| `memory_layer_probe` | `--fail-on-unit-exposure` | 2 | 2 | ⚠ **两机都红** ⇒ 已登记（单位域暴露） |
| `model_gateway_probe` | `--fail-on-config-drift` | 2 | 0 | ⚠⚠⚥ **两机不一致** ⇒ **#40**：mini 3 处悬空引用 · 全在 `[policies]` 死配置里 ⇒ 假红 |
| `model_gateway_probe` | `--fail-on-declaration-drift` | 0 | 0 | 绿 |
| `model_gateway_probe` | `--fail-on-route-ambiguity` | 4 | 4 | ⚠ **两机都红** ⇒ 已登记 **#46**（`Self` 不参与匹配） |
| `model_gateway_probe` | `--fail-on-shared-key` | 0 | 0 | 绿 |
| `plan_coverage_probe` | `--fail-on-declaration-drift` | 0 | 0 | 绿 |
| `plan_coverage_probe` | `--fail-on-plan-drift` | 0 | 0 | 绿 |

## 退出码语义（⚠ 同一段代码里，不同面用不同码）

⚠⚠⚥ **⚠ 退出码的含义【不跨探针统一】** —— ⚠ **同一个 5 在 `agent_cell` 是「路径分叉（红）」，在 `curation_candidates` 是「本层不可判（不是红）」**
⇒ ⇒ ⚠ **⇒ 判「红不红」必须逐探针查这一节**，⚠ **不能只比「非零」**

| 探针 | 退出码语义 |
|---|---|
| `agent_cell_probe` | ⚠ **1** 工作区不存在（没跑起来）· 2 读数产物过期 · **3** 读数被当成 0 · **5** 状态目录分叉 · 6 本机声明漂移 |
| `bot_dispatch_probe` | 2 注册表漂移 · 7 worker 掉了 · 8 身份不匹配 · **9** 派工链缺目标/身份 · 10 本机声明漂移 |
| `card_records_probe` | **1** 入参不合法（没跑起来）· **2** SSOT 分叉 · **3** 可见记录停更 · **4** 产出链无调度 · 5 周回顾无裁决燃料 · **6** 回执链断 · 7 本机声明漂移 · 8 卡片层不可判 |
| `compute_capability_probe` | 2 注册表漂移 · 3 探针碰了未授权资产 · **4** 能力覆盖差集 · 5 本机声明漂移 |
| `curation_candidates_probe` | **1** 根目录不存在/入参不合法（没跑起来）· **2** 单位域暴露 · 3 主环自指率超阈值 · **4** 主环无燃料 · **5** 本层不可判（域读不到 ⇒ 判定被抑制） |
| `goal_vision_probe` | 2 北极星漂移 · **3** 台账样本漂移 · **4** 仪表 schema 漂移 · **5** 登记处对账失败 · 6 本机声明漂移 |
| `home_domain_probe` | **2** 家庭域未接线 · 3 本机声明漂移 |
| `kems_pipeline_probe` | **1** kems 根目录不存在（没跑起来）· **2** 管道快照过期 · **3** gate 告警域 · **4** 控制面停更域 · 5 本机声明漂移 |
| `memory_layer_probe` | **2** 单位域暴露 · 3 本机声明漂移 |
| `model_gateway_probe` | **2** 配置漂移（路由名字对账）· 3 两台网关共用同一把 key · **4** 路由歧义（多落点）· 5 本机声明漂移 |
| `plan_coverage_probe` | 2 方案漂移 · 3 本机声明漂移 |

⚠⚠⚥ **⚠ 三个「不是红」的码，必须分开数、分开点名** ——

⚠ **exit 1 ＝ 探针自己没跑起来**（⚠ **探针的错**：⚠ 前置路径缺失 / 入参不合法）
  ⚠ ⚠⚠⚥ **MBP 的 `kems_pipeline_probe` 四个面全是 1** ⇒ ⇒ **那 4 个面在 MBP 上【压根没被判定】**
  ⚠ ⇒ ⇒ **不能记成「红」**（⚠ **那是探针的错，不是机器的错**）

⚠ **exit 5（在 `curation_candidates` 里）＝ 本层不可判**（⚠ **机器的错**：⚠ 域读不到）
  ⚠ ⇒ ⇒ **也不能记成「红」**（⚠ §5.60：⚠ **不可判 ≠ 0**）
  ⚠ ⚠⚠⚥ **⚠ 而且它是【间歇的】** —— ⚠ **2026-10-27 实测：MBP 上 `--fail-on-no-fuel` 15 次里出现过 1 次 exit 5（vault 域读不到），其余 14 次全是 exit 4**
  ⚠ ⇒ ⇒ **⇒ 快照必腐**（⚠ 这条面在两次读数之间会变色 ⇒ ⇒ **不许把一次读数当结论**）

⚠ **exit 0 ＝ 绿** —— ⚠ **但它绿的是【这一面】，不是【这个探针】**

⚠ ⚠⚥ **⚠ 所以「两机都非零」这个数本身也不是答案** —— ⚠ **它混了「红」和「没跑起来」**
⇒ ⇒ ⚠ **⇒ 本表分开记：「两机都红 14」与「含没跑起来 3」**（⚠ 41 个面里）

## 边界（⚠ 这份清单不管的事）

⚠ **它只回答「哪些面红了」** —— ⚠ **不回答「红了要不要修」**。
⚠ **红的面大多对应已登记的待办** ⇒ ⇒ ⚠ **本清单的作用是【让绿灯的边界可见】，不是新增门禁**。

⚠⚠⚥⚠▣ **⚠ 本清单自己的边界（三条）** ——

① ⚠ **它是一份【快照】，不是常驻门禁** —— ⚠ **实测日期写在表头**（⚠ 2026-10-27）
  ⇒ ⇒ ⚠ **⇒ 读数会腐**（⚠ 上文已证：⚠ 同一个面 15 次里会变色 1 次）
  ⇒ ⇒ ⚠ **⇒ 想拿当前状态，就重跑 `scripts/opt_in_faces.py`**
  ⚠⚠⚥ **⚠ 而【同一天的两轮读数也会不同】** —— ⚠ **2026-10-27 当天两轮实测**
  ⇒ ⇒ ⚠ **⇒ 第一轮两机判定不一致 4 个面；第二轮变成 6 个**（⚠ MBP 侧多红 2 个）
  ⇒ ⇒ ⚠ **⇒ 而其中 1 个是【我自己的修法造成的】**（⚠ MBP 台账又长了 ⇒ ⇒ 刷回声明后归零）
  ⇒ ⇒ ⚠ **⇒ 另 1 个是【间歇的】**（⚠ `curation --fail-on-self-reference` 复跑 3/3 全绿）
  ⇒ ⇒ ⚠⚠⚥ **⇒ ⇒ 「两机都红 14」这个数是稳的；「不一致 4/6」不是** ⇒ ⇒ **⇒ 不一致数别当指标**

② ⚠ **它不判红** —— ⚠ **红的面大多是【已登记的待办】**，⚠ **把它们挂成 CI 门禁就是恒红**
  ⇒ ⇒ ⚠ **⇒ CI 上的真闸是【合同测试】**（⚠ `tests/test_plan_coverage_probe.py`），
  ⚠ **不是这份表**

③ ⚠ **它只覆盖 `--fail-on-*` 这一类面** —— ⚠ **探针还有【不带旗标就跑不出判定】的路径**
  ⇒ ⇒ ⚠ **⇒ 这类路径不在本清单里**（⚠ 例如 ⚠ `--mode` 变体只是同一条面的另一种调用）

⚠⚠⚥ **⚠ 而【面不许悄悄长出来】这条是有判据的** —— ⚠ **源码里的面数与本表的行数必须相等**
⇒ ⇒ ⚠ **⇒ 那是 `scripts/plan_coverage_probe.py` 的 `audit_opt_in_faces()`（⚠ §5.118）**
⇒ ⇒ ⚠ **⇒ CI 会拦住「源码新长了一个面、清单没登记」**
