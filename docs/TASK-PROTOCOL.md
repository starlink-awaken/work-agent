# local-brain 统一任务协议 v0.1（lb-task/0.1）

**来源：** handoff `docs/02-TARGET-ARCHITECTURE.md` §4 任务标准 → 首个落地实现：vm-code-01 worker
**原则：** 跨域（单位/家庭/云端）协作前先统一"普通话"；字段宁少勿错，v0 不做的明确写不做。

## 1. 状态机（v0）

```
running ──→ succeeded | failed
   │
   └─(worker 失联/重启)─→ outcome_unknown   ← 结果未知，调用方禁止自动重试有副作用任务
```

- v0 同步执行（提交即运行）。`queued/leased/approval_required` 为 v1 预留，v0 一律直接 `running`。
- worker 重启后内存任务表清空 → 未取结果的任务视为 `outcome_unknown`（调用方凭 `idempotency_key` 可安全重放**无副作用**任务）。

## 2. 任务信封（POST /jobs）

```json
{
  "cmd": "python3",                      // 必填，必须在 worker 白名单内
  "args": ["-c", "print(1)"],            // 可选，≤16 个
  "timeout": 30,                          // 可选，秒，≤120
  "data_class": "public",                // 必填: public | internal ；其他值拒收（400）
  "idempotency_key": "my-task-20261019"  // 可选；同 key 重复提交返回原结果 + deduplicated:true
}
```

Header: `X-Token: <worker token>`；Content-Type: application/json

## 3. 响应

```json
{
  "protocol": "lb-task/0.1",
  "job_id": "37ce976eeef1",
  "status": "succeeded",          // running|succeeded|failed
  "submitted_at": "2026-10-19T09:37:45+08:00",
  "exit_code": 0,
  "stdout": "...",                 // 截断至 4000 字符
  "stderr": "...",                 // 截断至 2000 字符
  "deduplicated": false            // 仅幂等重放时为 true
}
```

- v0 结果**内联**返回（`result_ref` 为 v1 分布式存储预留，现恒为 null）。
- 错误：`401 bad token` / `400 cmd not allowed` / `400 data_class not allowed` / `400 limits exceeded` / `404 job not found`

## 4. 数据分级守卫（红线落地）

| data_class | 含义 | worker 策略 |
|---|---|---|
| `public` | 公开网页/公开数据 | 放行 |
| `internal` | 个人/家庭内部数据 | 放行（仅限单位实验网内的可信调用方） |
| `unit-restricted` | 单位业务数据 | **协议层拒收**——worker 拒绝执行，防止单位资料进入个人执行域 |
| `home-private` | 家庭隐私数据 | v0 同上拒收；待家庭域建立独立执行节点后启用 |

## 5. 能力与身份（v1 预留字段，v0 不校验）

`caller / allowed_capability / tool_version / approval_ref / lease / deadline` —— 在主调度中心（M4 mini）出现后启用；v0 由 token 即身份。

## 6. 端点

| 端点 | 说明 |
|---|---|
| `POST /jobs` | 提交（见上） |
| `GET /jobs/{id}` | 查结果（需 token） |
| `GET /health` | 存活探针（免 token，仅 `{"ok":true}`） |
| `GET /metrics` | `{total, succeeded, failed, rejected, by_cmd}`（需 token） |

## 7. 实现登记

- v0.1 参考实现：`vm-code-01:/opt/worker/app.py`（systemd `worker.service`）
- 监控采集：MBP `um870_monitor.sh`（/health + /metrics）
