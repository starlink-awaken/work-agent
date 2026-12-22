#!/bin/bash
# 每日真实负载：MBP(调度雏形) → worker(101) 执行公开信息采集 → 结果归档 → 推送摘要
# 任务注册：scripts/tasks/*.py（公开数据源，data_class=public）
set -uo pipefail
BASE="$HOME/Project/work-agent"
DATE=$(date +%F)
RES="$HOME/Results/localbrain/$DATE"
mkdir -p "$RES"
SUMMARY=""
FAIL=0
submit() { # $1=worker_url $2=token $3=name $4=payload_json $5=outfile
  local st http_code curl_rc
  http_code="000"
  curl_rc=0
  # 响应体直接落结果文件，HTTP 状态另行捕获；传输错误可能发生在任务已被接收之后，故不能自动重试。
  http_code=$(printf 'Content-Type: application/json\nX-Token: %s\n' "$2" |
         curl -q --noproxy '*' -sS --max-time 180 -X POST "$1/jobs" \
           --header @- -d "$4" -o "$5" -w '%{http_code}') || curl_rc=$?
  [ -n "$http_code" ] || http_code="000"
  if [ "$curl_rc" -ne 0 ]; then
    st="outcome_unknown"
    echo "SUBMIT_OUTCOME_UNKNOWN name=$3 curl_rc=$curl_rc http=$http_code" >&2
  elif [[ "$http_code" =~ ^4[0-9][0-9]$ ]]; then
    st="rejected"
    echo "SUBMIT_REJECTED name=$3 http=$http_code" >&2
  elif [[ "$http_code" =~ ^5[0-9][0-9]$ ]]; then
    st="outcome_unknown"
    echo "SUBMIT_OUTCOME_UNKNOWN name=$3 http=$http_code" >&2
  elif [[ "$http_code" =~ ^2[0-9][0-9]$ ]]; then
    st=$(python3 - "$5" <<'PY'
import json, sys
try:
    with open(sys.argv[1], encoding="utf-8") as f:
        data = json.load(f)
except (OSError, ValueError, TypeError):
    print("outcome_unknown")
else:
    print(data.get("status", "outcome_unknown"))
PY
)
    [ "$st" != "outcome_unknown" ] || echo "SUBMIT_OUTCOME_UNKNOWN name=$3 http=$http_code response=unparseable_or_missing_status" >&2
  else
    st="outcome_unknown"
    echo "SUBMIT_OUTCOME_UNKNOWN name=$3 http=$http_code curl_rc=$curl_rc" >&2
  fi
  # v0 同步执行，只有 succeeded 算通过；传输中断和 5xx 不自动重试，避免重复副作用。
  [ "$st" = "succeeded" ] || FAIL=$((FAIL+1))
  SUMMARY="$SUMMARY $3:$st"
}
T101=$(cut -d= -f2 "$BASE/.secrets/worker-token-101")
T102=$(cut -d= -f2 "$BASE/.secrets/worker-token-102" 2>/dev/null)
W101="http://192.168.77.11:8080"
W102="http://192.168.77.12:8080"

# —— 101 python 任务 ——
# 三层超时预算必须端到端自洽（tests/test_daily_jobs_budget.py 机器校验）：
#   任务内最坏耗时  ≤  任务文件里的 budget-seconds  ≤  payload timeout  <  curl --max-time
# 2026-10-22 订正：payload timeout 原为 60，而 weather.py 的回退链最坏是
#   25 + sleep(2) + 25 + sleep(2) + 40 = 94s —— 预算被打破，任务即使拿到数据也会被
#   worker 在 60s 杀掉（表现为 status=failed / stderr=timeout，与「真的失败」无法区分）。
for task in "$BASE"/scripts/tasks/*.py; do
  [ -e "$task" ] || continue
  name=$(basename "$task" .py)
  script=$(cat "$task")
  payload=$(python3 - "$name" "$script" << 'PY'
import json, sys
name, script = sys.argv[1], sys.argv[2]
print(json.dumps({"cmd": "python3", "args": ["-c", script], "timeout": 120,
                  "data_class": "public"}))
PY
)
  submit "$W101" "$T101" "$name" "$payload" "$RES/$name.json"
done

# —— 102 node/浏览器任务 ——
for task in "$BASE"/scripts/tasks/102/*.js; do
  [ -e "$task" ] || continue
  name=$(basename "$task" .js)
  [ -n "$T102" ] || { SUMMARY="$SUMMARY $name:no-token"; FAIL=$((FAIL+1)); continue; }
  script=$(cat "$task")
  payload=$(python3 - "$name" "$script" << 'PY'
import json, sys
name, script = sys.argv[1], sys.argv[2]
print(json.dumps({"cmd": "node", "args": ["-e", script], "timeout": 90,
                  "data_class": "public"}))
PY
)
  submit "$W102" "$T102" "102-$name" "$payload" "$RES/102-$name.json"
done

# 生成摘要（从结果抽取关键字段）
DETAIL=$(python3 - "$RES" << 'PY'
import json, sys, glob, os
res = sys.argv[1]
lines = []
for f in sorted(glob.glob(os.path.join(res, "*.json"))):
    try:
        d = json.load(open(f))
        inner = json.loads(d.get("stdout") or "{}")
        name = os.path.basename(f)[:-5]
        if name == "fx": lines.append(f"USD/CNY {inner.get('USD_CNY')}")
        elif name == "weather": lines.append(f"上海 {inner.get('temp_c')}°C {inner.get('desc')}")
    except Exception:
        lines.append(f"{os.path.basename(f)} 解析失败")
print(" | ".join(lines) if lines else "无结果")
PY
)
echo "$(date '+%F %T')$SUMMARY :: $DETAIL" >> /tmp/localbrain-daily.log
"$BASE/scripts/push_alert.sh" "每日简报 $DATE" "$DETAIL"
echo "DONE $SUMMARY :: $DETAIL"
# 有任务失败 → 退出码非零，供 launchd 与巡检识别（此前恒 exit 0，失败静默）
[ "$FAIL" -gt 0 ] && { echo "FAILED_TASKS=$FAIL" >&2; exit 1; }
exit 0
