# 环 I 个人裁决五步 Runbook（2026-10-30 · 源自首次成功闭环）

> [已验证] 本页每一步都实际走过：2026-10-29 `episode_a492c8aef1ea` 全链走通，
> `goal_vision_probe` 判定 **HAS_QUALIFYING_EPISODE**、12 段规范链逐段非 0。
> 这是北极星「每周 ≥3 次合格裁决」的唯一产分子路径。

## 前置条件（一次性，已就绪）

| 项 | 状态 | 位置 |
|---|---|---|
| cockpit dashboard | 需在跑（8091） | `pkill -f cockpit-dashboard; (nohup /usr/bin/env PERSONAL_SIGNAL_DIR=~/Documents/@驾驶舱/SIGNALS COCKPIT_DASHBOARD_PORT=8091 COCKPIT_KEYS_FILE=~/Workspace/projects/cockpit/config/api_keys.yaml ~/.local/bin/cockpit-dashboard >> ~/.local/log/cockpit-dashboard.log 2>&1 & disown)` |
| 个人确认 API key | 已生成 | `~/Workspace/projects/cockpit/config/api_keys.yaml`（600；`principal:xiamingxing`） |
| 素材卡 | 需在信号目录 | `~/Documents/@驾驶舱/SIGNALS/*.md`（可从 `CARDS/` 拷真实卡） |

## 五步（每次裁决）

```bash
# 0) 环境（每个新终端窗口）
key=$(grep '^    key:' ~/Workspace/projects/cockpit/config/api_keys.yaml | awk '{print $2}')
export COCKPIT_API_URL=http://127.0.0.1:8091 \
       COCKPIT_PERSONAL_CONFIRMATION_API_KEY=$key \
       COCKPIT_PERSONAL_CONFIRMATION_PRINCIPAL_ID=principal:xiamingxing
P=principal:xiamingxing

# 1) setup（幂等，首次或换 principal 后）
cockpit workflow mesh personal setup --principal $P

# 2) ingest —— item-id 是 base64(相对路径含.md)，不是明文文件名！
B64=$(printf '%s' 'DEBT-ENFORCE-2026-10-27-morning-briefing-md.md' | base64)
cockpit workflow mesh personal ingest --item-id $B64 --principal $P
# 记下输出的 episode_xxx

# 3) confirm —— 人工确认 mandate（人证：Decision→Outcome 间隔=真实秒数）
cockpit workflow mesh personal confirm  --episode-id episode_XXX --principal $P

# 4) draft
cockpit workflow mesh personal draft    --episode-id episode_XXX --principal $P

# 5) feedback —— 你的真实裁决
cockpit workflow mesh personal feedback --episode-id episode_XXX --principal $P --verdict accept
```

## 五道已排掉的坑（报错 → 原因 → 解法）

| 报错 | 原因 | 解法 |
|---|---|---|
| `Connection refused :8090` | 默认端口被 magpie-webdav 的 rclone 占用 | 起 8091 ＋ `COCKPIT_API_URL` |
| `missing_config` / `item_not_found` | dashboard 没带 `PERSONAL_SIGNAL_DIR` env（nohup 前置 env 对 shebang 脚本会丢） | 用 `/usr/bin/env VAR=… cmd` 形式起 |
| `personal_signal_ingest_invalid` | `--item-id` 要 **base64(相对路径)** | `printf '%s' '文件名.md' \| base64` |
| `personal_confirmation_auth_required`（401） | 没带 `COCKPIT_PERSONAL_CONFIRMATION_API_KEY`（专用 key，scope=personal-confirmation） | 见步骤 0 |
| `personal_confirmation_authority_invalid`（409） | principal 用了 `principal:alice` —— **fixture 身份被生产路径故意拒绝**（防假人证） | 必须用真人身份 `principal:xiamingxing`（setup/ingest/confirm/draft/feedback 全链一致） |

## 走完验证（30 秒）

```bash
cd ~/Project/work-agent && python3 scripts/goal_vision_probe.py | grep -E '规范链 12 段|规范链口径'
```
期望：`HumanAdjudication.v1=N`（N 随裁决次数涨）、`合格 N / 5`。

⚠ 探针读台账已是 WAL 感知（2026-10-29 修，PR #198）——若换机器复用此 runbook，先确认该修复在位，
否则未 checkpoint 的事件会假阴性。

## 周达标口径

北极星：每周 ≥3 次**合格**裁决（12 段链完整）⇒ 计入 `consecutive_qualifying_weeks`（门槛 12 周）。
素材来源：`mof-enforce` 每日自动为层违规造卡（cron 05:50）——天然裁决素材，从 `CARDS/debts/` 挑拷进 `SIGNALS/` 即可。
