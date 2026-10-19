#!/bin/bash
# 手机推送告警：把 Bark URL 存入 .secrets/push-url 即启用（经本机代理出网）
# 用法: push_alert.sh "标题" "内容"
MSG_URL="$HOME/Project/work-agent/.secrets/push-url"
[ -f "$MSG_URL" ] || { echo "未配置 .secrets/push-url，跳过推送"; exit 0; }
URL=$(cat "$MSG_URL")
TITLE=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" "$1")
BODY=$(python3 -c "import urllib.parse,sys;print(urllib.parse.quote(sys.argv[1]))" "$2")
curl -s --max-time 10 -x http://127.0.0.1:7890 "$URL/$TITLE/$BODY" >/dev/null
