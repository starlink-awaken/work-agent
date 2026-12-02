# Compute Fabric facts correction — code review

审阅范围：`docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md` 本轮事实订正；只读，未修改产品文件。

## 证据核对

- i9 订正成立：`config/assets.json:656-674` 将 `i9-14900` 登记为 `Intel Core i9-14900HX 24C/32T（实测）`；`config/machine-anchors.json:291-316` 进一步明确为 `24C/32T 实测 nproc=32`。计划的 `24 核 / 32 线程`、并将 `nproc=32` 解释为逻辑处理器数（计划 `:123-125`）与两份登记一致，没有把线程数误写为物理核心数。
- 云端与实验网边界订正成立：`fleet-ops/inventory/hosts.toml:95-105` 的 `muse` 是 `zone=cloud`、`status=unregistered`，备注仅有 2026-10-24 的不可达记录；`hosts.toml:110-127` 的 `bot-01` 是 `role=worker`、`zone=lab`、带实验网 LAN 地址。因此计划 `:20`、`:62`、`:83` 不再把 `bot-01` 当云端中继，且没有把 `muse` 伪装成已绑定实例，结论准确。
- 范围计数自洽：计划 `:42-83` 有六个具名设备（MBP、unit Studio、home Studio、mini、i9、Y7000P）及一个未绑定云端候选；标题已不再暗示“七个已验收节点”。
- Mermaid/Gantt：本轮更改的 Gantt 条目（计划 `:213`）采用唯一的 `des8`、`after des7` 与 `1d`，与前序依赖链一致；拓扑中云端节点不再持有 `bot-01` 身份。`mmdc` 受本机缺少 `chrome-headless-shell` 阻断，未能作渲染级验证；这不是文档语法失败证据。

## Skill perspective

已在可用技能根检索 `remove-ai-slops` 与 `programming`，未发现可加载的 `SKILL.md`，故按任务提示的准则人工执行检查。该差异没有生产代码或测试文件；不存在删除式测试、常量镜像测试、提示词脆弱测试、未类型化逃逸、无关解析/归一化或额外抽象。结论：不违反这两个视角。

## Findings

### CRITICAL

无。

### HIGH

无。

### MEDIUM

- `docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md:51,78,93,147`：虽然 `:20`、`:89` 和 `:217-220` 已正确区分历史/目标与部分验证，拓扑/资产表仍把 unit Studio 称为“生产级代码推理主力（站）”，并把同步命令称为“生产级同步命令标准”。现有现场记录只证明 Tailnet 上的基本服务/有限功能 smoke，明确未验收吞吐、稳定性、同步复制、受管路由或鉴权。该措辞仍可能让读者将设计定位误读为已验收能力。建议将这些标签统一改成“目标生产主力/候选同步命令”，或直接附同一行的验收限定。

### LOW

- Mermaid 渲染级检查因本机 `mmdc` 缺失 Chromium 依赖未运行；静态结构未发现本轮引入的 Gantt 依赖或标识符冲突。后续 CI/具备浏览器的环境宜渲染三张 Mermaid 图作补证。

## 验证

- `git diff --check -- docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md`：通过。
- `python3 -B scripts/project_check.py`：`PROJECT_CHECK_PASSED`（仅仓库准备/文档与 shell 静态检查，不代表运行态验收）。
- 未运行测试：本轮为文档事实订正，无对应生产代码或测试差异。

## Verdict

```json
{
  "codeQualityStatus": "WATCH",
  "recommendation": "APPROVE",
  "blockers": []
}
```

结论：i9、`bot-01`、`muse`、七节点范围与云端候选的本轮订正有来源支撑，建议批准；MEDIUM 项是避免剩余“生产级”措辞越过本文已明确的验收边界，不阻断这一次事实更正。

---

## 复核附记（production-level / warehouse authority 订正后）

复核时间：2026-11-07；只读检查，未修改计划。

### 已消除的部分

- 计划 `:51`、`:78`、`:93` 与 `:101` 已将 unit Studio 统一调整为“目标推理/代码推理主力候选”，并在 `:51`、`:78` 明确将服务、授权、生产准入、匿名访问风险和稳定吞吐交由第六节证据判定。这消除了上一轮所指的 unit Studio “production-level/production-primary”过度表述。
- 计划 `:137-149` 将 Level 2 调整为“目标全域模型主库（权威归属与当前载荷待核）”，并将同步命令降格为历史设计的“候选同步命令接口（实现与现场验收未证）”。这两个局部修订正确。

### 仍存在的 MEDIUM

- `docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md:37,56,79,150-157` 仍把家庭 Studio 的 849GB 仓直接描述为“全域 Single Source of Truth”“全域模型总库”及“总库/母库”，没有与 `:137` 的“权威归属与当前载荷待核”一致地加上目标或待核限定。` :37` 虽处在“核心设计原则”，仍是陈述式的既成权威归属；`:56`、`:79` 的拓扑/资产表也容易被读作当前事实。故模型仓权威归属的过度表述只被局部消除，尚不能视为全文件完全一致。

### 更新 verdict

```json
{
  "codeQualityStatus": "WATCH",
  "recommendation": "APPROVE",
  "blockers": []
}
```

当前 unit Studio 的 MEDIUM 已关闭；剩余仓库权威归属一致性为非阻断 MEDIUM。若希望本计划完全遵守自身证据边界，应将上述四处改为“目标/候选模型主库（权威归属待核）”，并保留历史容量读数的时间限定。复核后运行 `python3 -B scripts/project_check.py` 通过。

---

## 最终复核附记（第二次订正后）

复核时间：2026-11-07；只读，未修改计划。

- 原则层已一致：计划 `:36-38` 将主力、主库和网关都表述为候选/目标，并明确主库权威关系、载荷、同步实现与回执待核。
- 视觉拓扑与资产表已一致：` :51`、`:56-57`、`:78-80` 将 unit Studio、home Studio、mini 的角色改为候选或历史读数；不再把它们作为已验收生产能力或既成权威主库。
- 存储与同步层已一致：`:137-144` 将 Level 2/3 设为目标与待核能力；`:147-158` 将 `sync-models` 明确为尚未验证的目标接口。
- 仍可见的 `sync-models P2P 高速管线`（`:70`）及“当前激活模型”（`:135`）位于整张目标拓扑/目标存储架构中，且紧邻或受 `:20`、`:129`、`:142-144` 的证据边界约束；在本轮的语义上下文中不足以构成把能力写成已验收事实的问题。

本轮无 CRITICAL / HIGH / MEDIUM / LOW findings。`git diff --check` 与 `python3 -B scripts/project_check.py` 均通过。

```json
{
  "codeQualityStatus": "CLEAR",
  "recommendation": "APPROVE",
  "blockers": []
}
```
