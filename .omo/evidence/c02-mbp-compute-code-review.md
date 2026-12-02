# C02 MBP compute follow-up — read-only review

审阅对象：

- `docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md:308-314`
- `tasks/PROGRESS.md:3346-3350`
- `.omo/evidence/c02-mbp-compute-readonly-20261106T175536Z.json`

## 事实核对

- 回执 JSON 合法；其 `measured_at=2026-11-06T17:55:36Z` 对应 2026-11-07 01:55:36 CST，与两份文字记录的“01:55 CST”一致。
- 模型 API 的事实与边界一致：回执记录 loopback `/v1/models` 的 HTTP 200、`model_id_count=11`、`model_ids_retained=false`；计划 `:310` 和进度 `:3348` 均正确限定为“清单 API 可读”，没有把它升级为权重就绪、推理或性能验收。
- 存储事实与边界一致：回执记录 `/Volumes/Model` 不存在，`/Volumes/MODEL-STORE` 是挂载目录、总量 1907.53 GiB、可用 1907.25 GiB；计划 `:312` 与进度 `:3349` 均未将该路径等同于目标模型盘。
- 独立复跑只读元数据检查：`/usr/sbin/diskutil info` 对两个路径均返回 exit 1，原文为“unable to use the DiskManagement framework”；`/Volumes/MODEL-STORE` 当前仍为 `/dev/disk5s1` 的 APFS 挂载，`df` 读数与回执容量四舍五入一致。该挂载点读数不提供底层物理设备身份，因此维持 `UNJUDGEABLE` 是正确的，不应由 `/dev/disk5s1` 外推成已确认物理盘。
- 回执权限实际为 `0600`（`-rw-------`）。对回执和本轮新增文字进行敏感模式检查，未发现模型 ID/模型名、权重文件名、API key、Bearer token、密码或密钥值；只保留模型数量和端点路径。

## Skill perspective

此前已在可用技能根检索 `remove-ai-slops` 与 `programming`，未发现可加载的对应 `SKILL.md`；按其审阅准则人工检查。本轮无生产代码或测试差异，不存在删除式/镜像/脆弱测试、无关解析或抽象扩张问题。

## Findings

### CRITICAL

无。

### HIGH

无。

### MEDIUM

- `docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md:308-314`：C02 现场续核追加在文档的版本落款（`:304-306`）之后，而前言 `:20` 声称现场事实见“第六节”。事实内容本身准确，但位置使该段落脱离既有“实施与落地路线图 / 现场状态复核”结构，也使第六节指针不再完整。建议移动到第六节的其他现场续核之后、最终落款之前；不要改变证据限定词。

### LOW

无。

## Verdict

```json
{
  "codeQualityStatus": "WATCH",
  "recommendation": "APPROVE",
  "blockers": []
}
```

结论：C02 的 HTTP/model-list、卷挂载、DiskManagement 失败的不可判语义、无模型/权重泄漏与 `0600` 权限均准确；唯一非阻断问题是现场续核段落应归入第六节而非置于落款之后。

---

## Finding closure — 2026-11-07

原 MEDIUM finding 保留为历史审阅记录，现已关闭。

关闭证据：计划中的 C02 续核现位于第六节末尾的 `### 现场只读续核（2026-11-07 01:55 CST）`（`docs/architecture/2026-11-06-COMPUTE-FABRIC-COMPREHENSIVE-PLAN.md:293-299`），之后才进入第七节与文档落款（`:301-314`）。因此前言“现场事实见本文第六节”的指针重新完整，段落结构无异常；本次只移动位置，原有 HTTP、卷身份、不可判和脱敏边界均保持不变。

更新 verdict：

```json
{
  "codeQualityStatus": "CLEAR",
  "recommendation": "APPROVE",
  "blockers": []
}
```
