#!/bin/bash
# 每日真实负载：MBP(调度雏形) → worker(101) 执行公开信息采集 → 结果归档 → 推送摘要
# 任务注册：scripts/tasks/*.py（公开数据源，data_class=public）
set -uo pipefail
BASE="$HOME/Project/work-agent"
DATE=$(date +%F)
RES="$HOME/Results/localbrain/$DATE"
mkdir -p "$RES"
TOKEN=$(cut -d= -f2 "$BASE/.secrets/worker-token-101")
W="http://192.168.77.11:8080/jobs"
SUMMARY=""

for task in "$BASE"/scripts/tasks/*.py; do
  name=$(basename "$task" .py)
  script=$(cat "$task")
  payload=$(python3 - "$name" "$script" "$DATE" << 'PY'
import json, sys
name, script, date = sys.argv[1], sys.argv[2], sys.argv[3]
print(json.dumps({"cmd": "python3", "args": ["-c", script], "timeout": 60,
                  "data_class": "public", "idempotency_key": f"daily-{name}-{date}"}))
PY
)
  resp=$(curl -s --max-time 90 -X POST "$W" -H "Content-Type: application/json" \
         -H "X-Token: $TOKEN" -d "$payload")
  echo "$resp" > "$RES/$name.json"
  st=$(echo "$resp" | python3 -c "import json,sys;print(json.load(sys.stdin).get('status','parse-err'))" 2>/dev/null || echo curl-fail)
  SUMMARY="$SUMMARY $name:$st"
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
