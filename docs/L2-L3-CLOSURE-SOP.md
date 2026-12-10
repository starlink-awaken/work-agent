# L2→L3 收口 SOP（验收门 → 合同测试的翻译模式）

> **为什么有这份 SOP**（2026-12-09 体系优化方案 P3 立项）：当日两轮审计实测——J01 卡在"4 个 down 计划符合性 + WAN 切换验收"、J05 卡在"应用级验证 + 清理 Owner"、观察台卡在"新鲜度合同 + 采纳授权"。**全部不是"造更多面板"，是最后一公里的收口纪律**。J01 已完整示范过这条路径（12-06 隔离实现 → 12-08 只读验收读数 → 验收读数进合同测试）；本 SOP 把它固化成四步，任何 L2 对象申请升 L3 都照此走。

**适用对象**：已被评为 L2（可重复运行）的体系对象（J01 网络健康、J05 隔离恢复、观察台 V0.2 等通用）。
**权威边界**：本 SOP 不新增权威——L 级定义以 Genesis 评审稿 §7 为准（L3 = 最小权限 + 独立停止 + 接班 + 实际故障/恢复演练通过）；SOP 只钉死"何时算数"。

## 四步

### STEP-1 · 演练前置：五要素单

目标 / 路径 / 影响 / 回滚 / 验证——**落档为 DEC 或任务附件，无五要素不启动**。
〔J05 的 DEC-20261209-09 已内置此纪律——含网络操作前必须先落单的明文。〕

### STEP-2 · 执行与回执

evidence JSON 必须带四字段：`observed_at`（时刻）/ `observer`（谁测的）/ `scope`（只读还是什么范围）/ `interpretation`——且 interpretation 必须含**诚实边界声明**。

**标准样例**（当日 VM99110 最终状态读回，tracki 作业）：

```json
"interpretation": "Confirms the isolated restore remains stopped, disconnected,
and excluded from autostart after the approved one-time boot check.
Does not establish application-level recovery."
```

**没验证的就说没验证**——"Does not establish X" 不是示弱，是这个体系信任的地基。

### STEP-3 · 验收翻译：回执断言 → hermetic 合同测试

回执的关键断言翻成合同测试，**夹具用回执的形状（schema），不是实时数据**——两台机跑出来的数必须一样。

J05 用例（W-X2 立项对象）：
- evidence schema 完整性断言（四字段存在且非空）
- interpretation 边界声明存在断言（含 "Does not establish" 或等价负向声明）
- 隔离三断言：`state=stopped` / `network_interfaces=[]` / `onboot=0`

### STEP-4 · 评级更新：双落地才改级

L 级变更仅当 **STEP-2 回执 + STEP-3 合同双落地**；单边不得改级。评级更新落在 Genesis 侧报告/看板，work-agent 侧落 PROGRESS——两边各记各的权威，不互相代写。

## 反模式（禁止）

| 反模式 | 为什么禁止 |
|---|---|
| 「计划完成 = 升 L3」 | 评审稿 DoD 明文：不把计划完成写成世界种子运行完成 |
| 「回执存在 = 升 L3」 | 无合同固化的回执是孤儿证据——下次实现漂移无人知晓 |
| 「面板显示健康 = 升 L3」 | L3 要的是实际故障/恢复演练通过，不是观测面变漂亮 |
| 只做 STEP-3 不做 STEP-2 | 合同夹具来自哪份回执？无溯源的夹具是虚构 |

## 完成判据（单对象收口）

```bash
# STEP-3 的合同测试绿 + 全量结论行绿：
python3 -B -m unittest tests.test_<对象>_isolation_contract
python3 -B -m unittest discover -s tests 2>&1 | grep -E '^Ran|^OK|^FAILED'
# STEP-4 的双登记：Genesis 侧报告引用回执 + 本仓 PROGRESS 落行
```

---

*SOP 落档于 work-agent（本仓义务）；Genesis 侧引用即可。2026-12-09 体系优化方案 P3 载体，W-X1 交付物。*
