import json, urllib.request
# budget-seconds: 45  (urllib timeout=40 + 余量；worker 的 payload timeout 必须 ≥ 它)
d = json.load(urllib.request.urlopen("https://open.er-api.com/v6/latest/USD", timeout=40))
print(json.dumps({"source": "open.er-api.com", "USD_CNY": d["rates"]["CNY"],
                  "updated": d.get("time_last_update_utc", "")}, ensure_ascii=False))
