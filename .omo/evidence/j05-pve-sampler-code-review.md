# J05 PVE 备份抽样修复：独立代码审查

范围仅限未提交的 `scripts/pve_backup_integrity_audit.py` 与
`tests/test_pve_backup_integrity_audit.py` 差异。未运行测试、未连接或操作任何机器。

## Skill-perspective check

当前可用技能列表中没有 `remove-ai-slops` 或 `programming`，因此无法加载其
`SKILL.md`；已按其要求人工核查测试是否只镜像实现、是否为删除式/同义反复测试，
以及生产代码是否引入无必要的解析、归一化或抽象。新增测试覆盖了真实失效边界，
没有发现上述测试或代码异味。

## Initial-review findings

### CRITICAL

无。

### HIGH

无。

### MEDIUM

- `scripts/pve_backup_integrity_audit.py:348-349`：`sample_pool` 的语义已从“本地存在
  的可抽样归档数”改成“本地与远端共有、可进行哈希比对的归档数”，但渲染文本仍称它为
  `本地存在可抽`。当本地留有已轮转的独有归档时，人工输出会把共有池误报为本地池，
  掩盖 `sample_local_pool` 与共有样本覆盖的差异。例如本地 2 个、其中 1 个远端共有时，
  输出会说“池 1（本地存在可抽）”。这违反本次修复要保留覆盖范围与未配对事实的目标。
  应将文案改为“共有可比池”，并最好同时显示 `sample_local_pool`，再批准。

### LOW

- `scripts/pve_backup_integrity_audit.py:281-283`：样本已经在远端目录快照中出现，随后
  `sha256_remote` 返回 `None` 既可能是轮转竞态，也可能是远端读取失败；现有状态名正确
  保留了两种可能，但注释只把它描述成轮转删除。建议改为与状态名一致的中性说明，避免
  后续运维把远端读取故障误判成正常轮转。

## Positive verification

- `pick_sample` 以远端文件名集合过滤后才按本地 mtime 排序，`local_only_archives`
  不会再进入哈希样本。
- 共有集合为空时会写入 `no_common_archives` 并使审计 fail-closed；新增测试同时断言
  哈希器不被调用。
- 远端目录已列出同名文件但哈希读取失败的情况保留在样本内，并以
  `remote_missing_or_unreadable` 归为不可判，和“源端轮转”事实区分开。
- `sample_local_pool` 保留了本地可读归档数，且仓内检索未发现除本脚本与该测试外的
  `sample_pool` 消费者。

## Verdict

- codeQualityStatus: WATCH
- recommendation: REQUEST_CHANGES
- blockers: 已在后续复审中解决，见下一节。

## Follow-up re-review (latest uncommitted diff)

仅重新阅读最新 diff 与对应源代码；未运行测试、未连接或操作任何机器。

此前 MEDIUM 已解决：`render()` 现在明确将 `sample_pool` 呈现为“`两端共有可比池`”，
并同时展示 `sample_local_pool` 为“`本地 mtime 可读归档`”
（`scripts/pve_backup_integrity_audit.py:348-350`）。新增合同
`SampleCoverage.test_render_names_common_pool_and_local_pool_separately`
（`tests/test_pve_backup_integrity_audit.py:226-235`）正好验证这两个分母和旧错误文案。

此前 LOW 也已解决：远端哈希 `None` 的注释现在准确表述为“同名归档缺失或远端哈希读取
失败”（`scripts/pve_backup_integrity_audit.py:281-284`），不再把读取故障误称为正常轮转。

复审未发现新增 CRITICAL、HIGH、MEDIUM 或 LOW finding：

- 独有本地归档被排除在共同哈希样本之外，且通过实际被调用的文件名断言覆盖；
- 空交集仍为 fail-closed，哈希器不调用，返回 `no_common_archives`；
- 已列入远端快照但哈希读失败仍保留为独立不可判样本；
- 新字段对没有 `sample_local_pool` 的旧 payload 使用安全默认值，不影响渲染过程；
- 新增测试验证可观察语义而非镜像内部排序或常量，未引入无关解析或抽象。

### Final re-review verdict

- codeQualityStatus: CLEAR
- recommendation: APPROVE
- blockers: 无
