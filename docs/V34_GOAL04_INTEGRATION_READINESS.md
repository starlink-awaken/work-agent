# GOAL-04 三入口接线就绪契约

状态：`READY_TO_IMPLEMENT`；本文只固化当前 `work-agent` 仓库中已合并的共享解析器能力、权威 Workspace 解锁条件、实施顺序与验收边界。不是原生 accepted Specification，不产生 claim、BET 或准入结果。当前权威阻塞事实以 `.omo/STATE.md` 为准：HEAD `4602ddb9…`、43 条 dirty、accepted Parser Spec 缺失。

## 已就绪资产

| 资产 | 位置 | 边界 |
|---|---|---|
| 共享解析器 | `lib/scene_card_document.py` | 纯读取、SafeLoader、拒绝重复键、两文档身份冲突、两文档场景卡歧义；写回仅更新已存在且等值的 lifecycle 镜像。 |
| 轻量调用辅助 | `lib/scene_card_tools.py` | 仅暴露 body 读取，不携带写权限、进程执行或网络能力。 |
| 解析器合同测试 | `tests/test_scene_card_document.py` | 只使用临时合成数据；已在本地通过 15 项测试，CI 现通过本项目工作流补充执行。 |
| 解析口径 | `docs/V34_PARSER_SPEC_DRAFT.md` | 仍是候选草案；不得当作 accepted Specification 或治理绑定。 |

三入口的实际路径在权威 Workspace 原生仓内：`bin/ssot/scene-card-review.py`、`bin/ssot/scene-card-lifecycle.py`、`bin/ssot/gen-scene-card-lineage.py`。当前 `work-agent` 仓库没有这三份源码，因此不能在本仓库完成接线提交，只能固化上述可复用实现与验收合同。

## 解锁前置条件

按既有红线，禁止触碰权威 Workspace，也不得用选择性复制 accepted Spec 解锁。开始接线前必须同时满足：

1. 权威 Workspace 原有 owner 完成 43 条 dirty 的收尾或明确归属；无 index 锁与跨 WIP 冲突。
2. integration 维护者核定整仓同步窗口；accepted Parser Spec 位于固定 integration root，带真实接受记录、BET、track/window、canonical 路径与 SHA 绑定。
3. 独立建立 fresh-main worktree，核对三个旧入口与 `lib/scene_card_document.py` 均来自该检出的当前路径；不从 dirty 主区复制改动，不依赖 `.pth` 或旧 `PYTHONPATH`。
4. `workflow_dispatch_helpers.py` 的 `ControlCapsuleSigner` 与 `workflow_mesh.py` 的既有 Lease 扩展仍按独立 FIX/WP 分别审议，不因场景卡接线合并未议事项。

## 接线实施顺序

1. **只读盘点**：记录权威 root/OMO HEAD、dirty 摘要、三个入口和既有生命周期测试的当前 SHA；不运行会自愈写状态的 bootstrap/status/compliance。
2. **API 对齐**：逐个入口从现有 YAML 读取切换到 `parse_scene_card_document()` 或 `load_scene_card_document()`；review、lifecycle 仍保留原有 required fields、返回格式、VALID_TRANSITIONS、v2 校验、readiness 和人工 actor 规则；lineage 解析失败必须带来源传播，不跳过坏卡。
3. **写回收敛**：lifecycle 的 transition/activate 和 review 的 promote 继续先执行原生业务校验，再调用 `update_scene_card_document()` 写回 canonical body；只有已存在且旧值相等的受约束镜像字段才同步 lifecycle，不新增镜像，不改 approval_state、activation 或本次未获准字段。
4. **定向测试**：使用临时合成卡对合法 FrontMatter+Body、无 frontmatter 单卡、重复键、状态冲突、双 schema、三文档、坏卡 lineage、shadow→assisted 写回往返做断言；写回后重解析必须保留文档顺序、既有 frontmatter 字段和无关 metadata。
5. **隔离执行**：在 fresh-main worktree 内提交源码与测试，运行三入口定向回归与既有 lifecycle/registry 测试；本地 `work-agent` 解析器测试一并执行并记录 Python、PyYAML、命令、退出码和日志 SHA。
6. **盲交接**：冻结 diff 与完整回执后进入既有 blind-handoff 流程；独立 verifier 必须自行执行合法与错误输入，不接受静态自评或 chunk 计数作为 token。

## 验收与停止线

| 项 | 通过条件 | 停止条件 |
|---|---|---|
| 读取一致性 | 三个入口对同一合法卡返回相同 `scene_id`、`lifecycle`，错误类型和来源可定位 | 任一入口仍保留私有 YAML 解析或旧库并行读取 |
| 错误传播 | 空、非 mapping、重复键、状态冲突、三文档、双 schema、lineage 坏卡均失败，不生成“成功”投影 | 任一错误被静默吞掉或降级成功 |
| 写回安全 | 仅 canonical body 与已声明等值 lifecycle 镜像同步；业务规则在写盘前通过；重解析成功 | 写盘后矛盾、新增未声明镜像、丢 frontmatter、绕过原生校验 |
| 无隐式副作用 | parser 调用不创建目录、写文件、联网、读取 authority 或启动进程 | 出现未声明写面 |
| 治理独立 | Scenario card 接线不解释为 Signer、Lease、运行准入或生产部署完成 | 将解析、状态写入或 claim 混为同一准入证据 |

完成后交付冻结 diff、源码 SHA、dirty 摘要、测试命令与日志、盲交接独立审查结果。所有未实际产生的结果保持 `NOT_RUN`，不得改写既有权威 Workspace 阻塞事实。
