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

## 8. 扩展 Worker 持久幂等守卫（源码合同，非部署回执）

`services/lb-worker/app.py` 的异步扩展及本节只适用于
`LB_GUARD_PERSIST=1`，不能代替上方历史同步 VM 合同。守卫默认关闭，
本节不启用任何实际节点上的开关，也不授权新的派工入口。

- 新提交必须提供非空字符串 `idempotency_key`。Worker 将规范化 JSON
  请求（含目标、域、租约、命令、参数等）及启用 HMAC 时的 caller key ID
  绑定至 `request_sha256`。完全相同的请求可读回同一 job；同 key 异请求
  或旧记录缺少摘要返回 409 `idempotency_conflict`，禁止换 key 盲重派。
- POST 202 仅表示接受，不是成功。重启后，可通过同 key 的已授权请求
  或 GET `/jobs/{job_id}` 读回持久记录。启用持久守卫和 HMAC 时，实时与
  历史 GET 回读均需要 `X-LB-Auth-Key` 与 `X-LB-Signature`；签名正文为
  路径 `/jobs/{job_id}`，签名格式仍为 HMAC-SHA256(key, key_id + ":" + 正文)。
  回读要求与登记时同 caller key ID；旧记录来源不明或 caller 不符时拒绝，
  不返回历史输出。key ID 仅作为共享 HMAC 密钥体系内的请求归属绑定，
  不等于独立凭据隔离。回读不重新执行命令，也不绕过 POST 的
  auth/lease/domain/target 守卫；未启用持久守卫的旧接口语义未改。
- 重启后没有当前进程证据的 pending/queued/running、缺失或相互矛盾的
  终态证据均为 `outcome_unknown`，exit_code 为 null；需对账而非自动重试。
  已持久终态必须匹配 job ID、请求摘要、完成时间、状态及输出摘要。
  `revoked` 仅证明该 key 被撤回，不证明既有副作用已被撤销。
  持久模式的所有 GET（包括进程仍在）都以已落库的 reservation 为准；
  内存终态不能覆盖撤回或持久化失败。记录缺失返回 404，存储不可读返回
  503，均不等同于任务已成功。
- 旧无身份摘要的记录不得自动绑定给新请求。上线需先核当前调用方和
  现存状态、演练备份/回滚；本轮仅离线合同测试，不声明生产准入。


## 9. 扩展 Worker 控制请求鉴权（源码合同，非部署回执）

当 `LB_GUARD_AUTH=1` 时，启用的撤回和取消操作必须先验证控制专用
HMAC 及提交时的 caller key ID，再允许读取或改变对应任务状态。
控制签名正文使用 `control:<METHOD>:<canonical-path>`，仍采用
HMAC-SHA256(key, key_id + ":" + 正文)。读取签名、提交正文签名
不能代替控制签名。持久模式以已登记 reservation 的 caller、任务及
请求摘要为准；缺失、非本人、身份不完整或内存/持久身份冲突时拒绝，
存储不可读取时返回 503。非持久鉴权模式的控制以当前内存中提交时
登记的 caller 为准。签名无效返回 401，归属不能确认时返回不披露任务
的 404；功能未开启仍返回 501。鉴权守卫关闭时保留旧协议行为，
不能将旧模式宣称为已鉴权。共享 HMAC 凭据下的 key ID 是请求归属绑定，
不等同于每个主体独立凭据隔离。

撤回是对应 reservation 的撤回记录，不表示已有副作用被撤销。控制请求
获准、进程终止和具有完整持久证据的终态是不同事实；本节不升级为已验证
的终止/回滚承诺，不授权变更实际部署开关或替代 OMO 原生任务权威。


## 10. 扩展 Worker 取消、执行围栏与终态证据（源码合同）

当 `LB_GUARD_CANCEL=1` 时，控制请求仍须遵守第 9 节。以下区分不改变
默认关闭行为，也不授权安装或启动实际 Worker。

- 在执行入口认领前获得确证的取消，设置本次执行围栏，迟到入口不得再启动。
  如果持久守卫开启，只有原 reservation 的确切身份及落库回读成功时返回
  `cancelled`；`cancel_evidence=never_started` 只表示这个入口未启动。
- 已认领执行收到取消时返回 202 `cancel_requested`，而不是已终止；
  容量只在执行线程得到直接进程退出证据后释放，信号发送或超时不等于退出。
  新进程句柄登记时会承接此前取消请求。已确认直接进程退出的取消记录
  `cancel_evidence=direct_process_exit_observed` 与实际直接进程退出码，
  不证明子孙进程、外部副作用或回滚。普通已成功终态不能被迟到取消改写。
- 已认领的守卫执行返回（包括超时/异常）但直接进程退出仍无法确认时，
  保留本进程槽位、句柄和未确认语义，
  不自动发下一任务、不盲重试；由既有控制面另行收敛。存储不可读、记录
  冲突、撤回中或持久证据未完整落实时，不把内存状态当终态成功。取消终态以原身份和输出/效果摘要回读，并增加对取消证据字段的规范化
  SHA-256（`cancel_evidence_sha256`，数据完整性校验而非独立签名）。旧取消
  记录没有新证据也不能通过新终态核验；重启后无证据的记录保持
  `outcome_unknown`。这不是跨进程重启后的全局容量恢复验收。
