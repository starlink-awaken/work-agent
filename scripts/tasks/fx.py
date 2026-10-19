import json, urllib.request
d = json.load(urllib.request.urlopen("https://open.er-api.com/v6/latest/USD", timeout=40))
print(json.dumps({"source": "open.er-api.com", "USD_CNY": d["rates"]["CNY"],
                  "updated": d.get("time_last_update_utc", "")}, ensure_ascii=False))
