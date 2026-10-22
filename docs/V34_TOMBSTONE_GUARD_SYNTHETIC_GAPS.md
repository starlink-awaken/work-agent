# Tombstone Guard 合成验证缺口与验收用例

对象是 `materials/extracted/v3.4/OMOStation-v3.4-GoalHarness-20261020/19-CANONICAL-FIXES/memory_tombstone_guard.py` 的包内实现。本文只定义隔离验证，不接入原生存储，不读取或恢复真实记忆，不作为生产验收。执行器为 [`scripts/storage/tombstone_guard_synthetic_check.py`](../scripts/storage/tombstone_guard_synthetic_check.py)。

## 已知缺口

1. 敏感主体缺少 consent 引用时自动填入 `DEFAULT_LOCAL_HOUSEHOLD_SCOPE`，没有执行注释声称的硬阻断。
2. 撤回只删除同 ID 的 vector 与 FTS 条目，没有遍历 `transformation_lineage`，也没有证明跨存储派生索引被清理。
3. `wal_path=None` 退化为非持久模式；WAL append 后只 `flush()`，没有强制 `os.fsync()`，崩溃窗口可能丢失撤回依据。
4. 快照记录缺少必填属性或正文字段时，恢复中途抛错可能导致部分行已写入。
5. 恢复阶段只按 record ID 阻断；不处理同 ID 重导入前的撤回依据损坏、丢失或乱序。
6. `query_active_memories` 只过滤当前内存索引，不能证明外部索引、缓存或备份副本不可见。

## 必须通过的隔离用例

1. **consent 行为固定**：分别记录敏感主体无 consent 时被自动放行的事实；修复后必须改为显式拒绝并保留原错误证据。
2. **lineage 级联**：构造同 ID 多条派生 lineage（vector、FTS、graph、summary），撤回后逐项断言不可达；仅同 ID两项清空不足以通过。
3. **WAL 崩溃语义**：正常写入后新进程可重放；模拟最后一行截断/空行/JSON损坏时必须拒绝启动或进入隔离态，不允许静默丢失。
4. **快照幂等**：同一快照重复恢复，阻断数与存储状态不变化。
5. **部分失败回滚**：第二条快照记录损坏时，当前实例不能保留第一条已写入的变更。
6. **查询不可见**：撤回后 active query、vector、FTS 均不可见；跨存储索引要调用对应真实入口，包内 dict 不作为生产证据。
7. **后端降级**：模拟任一后端失败时返回明确 degraded，而不是 `ok=true`。
8. **重导入阻断**：撤回后同 ID、同内容、同 source hash 均拒绝；WAL 丢失或损坏时也不能重导入。

## 现状判定（2026-10-22 20:31 CST）

已按上述 8 组用例执行隔离合成检查，实测 **2 PASS / 6 FAIL**：

| 用例 | 实测 |
| --- | --- |
| `consent_hard_block` | FAIL：无 consent 被自动填入 `DEFAULT_LOCAL_HOUSEHOLD_SCOPE` |
| `lineage_cascade` | FAIL：`graph` 与 `summary` 派生记录残留 |
| `wal_crash_semantics` | FAIL：最后一行截断后新进程静默丢失撤回依据 |
| `snapshot_idempotency` | PASS：重复恢复的阻断数和记录数不变 |
| `partial_failure_rollback` | FAIL：第二条快照记录损坏后仍保留 2 行 |
| `query_invisibility` | PASS：active query、vector、FTS 均不可见 |
| `backend_degraded_semantics` | FAIL：包内 guard 没有多后端降级接口 |
| `reimport_blocking` | FAIL：有 WAL 可阻断重导入，但 WAL 丢失后复活 |

完整 JSON 报告在本地证据目录
`reports/local/v34-goal03/tombstone-guard-synthetic-20261022/report.json`（不入 Git）。
复现命令：

```bash
python3 scripts/storage/tombstone_guard_synthetic_check.py \
  --report reports/local/v34-goal03/tombstone-guard-synthetic-20261022/report.json
```

因为 6 项失败直接命中“consent、级联撤回、崩溃安全、部分失败、后端降级、防复活”核心边界，
该包内 guard 仍为候选材料，不能用于真实恢复链或宣称防复活率 0。
