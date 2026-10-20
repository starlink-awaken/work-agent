# work-agent 上下文索引

先读 [AGENTS.md](AGENTS.md) 与 [筹备入口](docs/START_HERE.md)。

```mermaid
flowchart LR
  S[资料与原件] --> P[候选计划与差距]
  P --> W[既有 Workspace 权威实现]
  P --> O[舰队配置与运维]
  O --> I[Studio 推理节点]
  O --> E[UM870 与 Intel Worker]
  W --> V[真实证据与人工采纳]
```

日常运维保留既有 README 导航；新一轮实施从 `.omo/plans/2026-10-19-landing-plan.md` 开始。现状只以有时间戳的核验报告为准。
