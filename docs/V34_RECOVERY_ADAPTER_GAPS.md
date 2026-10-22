# 恢复与记忆撤回接线补充

GOAL-03 到货前静态审计；没有执行备份、恢复、prune、数据库打开或个人记忆读取。结论不覆盖实盘、NAS、Restic仓或VM可恢复性。

## 已有入口优先复用

审阅基线：root `fccce2b5b91594089a182ca6b794bee709aee88a`；runtime `345d3361eba1295c7970b5dbfaa39597874fcdd6`；kairon `3563c1ad75d96955ca1929480e0ed84dd0364766`；gbrain `4ff19163d1ebb98bb1b233483da02478bb41c141`；OMO `36c64babc893f76afaa8a4d9b0ac7d6cf3946315`。审阅时各检出干净。

| 能力 | 原生代码与符号 | 边界 |
|---|---|---|
| KEMS SQLite备份/恢复 | kairon `packages/kos/src/kos/kems/health.py::backup_sqlite_database/restore_sqlite_database`；`scripts/kems_backup.py` | SQLite backup API、完整性/外键/权限检查、默认拒绝覆盖；没有tombstone重放调用 |
| OMO在线快照 | `projects/omo/src/omo/event_ledger/snapshot.py::snapshot_ledger`；`omo_ledger.py::_cmd_snapshot` | 验schema、链、序列、源前缀；写provenance并明确authoritative=false，不切换正式权威 |
| Claims反回滚 | `workflow/claims_authority.py::_AuthorityStore.verify_high_water/reconcile_crash_tail/backup_now` | 恢复须保持DB、高水位、witness、manifest的一致关系；不能为恢复成功一起倒退保护依据 |
| MOS撤回 | kairon `packages/mos/src/mos/service.py::MemoryOS.forget`、`dual_track.py::DualTrackWriter.forget`、`persist.py::FileStore` | 已有RBAC、memory.forget审计及撤回状态持久化，不应新建第二个生产撤回写者 |
| GBrain删除与搜索排除 | `src/core/destructive-guard.ts::softDeleteSource/restoreSource/purgeExpiredSources`；`src/core/search/sql-ranking.ts::buildVisibilityClause` | archived/deleted_at与72小时误删恢复窗；误删恢复不等于永久隐私撤回 |
| 工作区冷备份 | root `bin/ops/cold-backup-drill.sh`、`restore-cold-snapshot.sh` | Git追踪文件、GPG与manifest；不是全量机器或活数据库一致性备份 |

上述是源码能力，不证明这些入口已在目标主机部署或28TB上演练。Claims `backup_now` 会清理第三组之后的有效旧备份，不能作为只读检查调用；冷备份dry-run/verify-only也可能创建、解密并删除临时文件。

## 包内guard不能直接替换这些存储

v3.4 `memory_tombstone_guard.py` 的主记录、向量和FTS是内存dict，恢复输入为List[Dict]，不是MOS MemoryEnvelope、KEMS GraphStore、GBrain sources/pages/chunks或VM的适配器。MOS原生生命周期raw/consolidated/pinned/forgotten也不等同包内平坦16字段和8态。

源码与声明有以下差异：

- 缺少敏感主体consent时填入 `DEFAULT_LOCAL_HOUSEHOLD_SCOPE`，没有执行注释声称的硬阻断。
- 撤回只删除同ID的两个dict项，没有遍历transformation_lineage或证明跨存储派生索引已清理。
- WAL只有append/flush；没有独立高水位、fsync或完整性链。`wal_path=None`还会成为非持久模式。
- 独立restore方法未接入上述原生恢复入口；同一旧快照若回滚数据和撤回日志，不能据此承诺防复活。
- 包内单测只证明临时目录一条合成记录的列表恢复行为，不证明Restic、VM或真实索引恢复。

原生也有需补的恢复门禁：MOS forgotten_ids与正文存在同一store.json中，恢复旧快照会一起回滚；InMemoryThetaBackend.upsert可清除同ID的forgotten标记。MOS forget的ok主要依据raw轨，后端可degraded，不能据此宣称所有索引均清理。GBrain restoreSource是误删恢复语义，不应默认覆盖永久撤回。

## 到货前可准备的最小恢复接口

1. 描述原生store/schema、代码pin、源/目标、快照摘要、原生sequence、独立撤回高水位、密钥引用与隔离目标；不记录正文或凭据。
2. 复用各原生备份/恢复API，禁止统一转换成包内dict后声称集成。
3. 激活前依次验证schema/完整性/链，取得未被旧快照覆盖的最新撤回依据，调用原生撤回/索引失效接口，验证查询不可见和未授权重导入被拒。缺依据、sequence落后或后端部分失败则停在隔离态。
4. 用完全合成数据覆盖旧快照含已撤回记录、同ID重导入、派生索引残留、撤回依据丢失/损坏与后端部分失败；再审议真实数据的恢复范围。
5. Restic/VM另取真实仓库、快照/任务ID、隔离恢复目标及可启动/功能回执；文件SHA不能替代可恢复性。

在fresh checkout的bin/scripts/docs、runtime源码/脚本指定后缀中未检索到Restic/vzdump/qmrestore接线；检索范围以外的主机配置、凭据和备份仓未读，因此不能断言全机没有配置。当前所有实际恢复与防复活验收保持NOT_RUN；3-2-1-1-0未获证明。

包内 guard 的合成验证缺口已细化为8组隔离用例，见 [Tombstone Guard 合成验证缺口与验收用例](V34_TOMBSTONE_GUARD_SYNTHETIC_GAPS.md)。通过这些用例仍只证明包内实现，不等于原生 MOS、KEMS、GBrain、VM或真实备份恢复链验收。
