import json, time, urllib.request
# budget-seconds: 100  (回退链最坏 = 25 + sleep2 + 25 + sleep2 + 40 = 94 + 余量；
#   worker 的 payload timeout 必须 ≥ 它，否则任务拿到数据也会被中途杀掉)

def fetch(url, timeout=25):
    return json.load(urllib.request.urlopen(url, timeout=timeout))

def open_meteo():
    url = ("https://api.open-meteo.com/v1/forecast?latitude=31.23&longitude=121.47"
           "&current_weather=true&timezone=Asia/Shanghai")
    d = fetch(url)["current_weather"]
    WMO = {0: "晴", 1: "基本晴", 2: "局部多云", 3: "阴", 45: "雾", 48: "雾凇",
           51: "毛毛雨", 53: "毛毛雨", 55: "毛毛雨", 61: "小雨", 63: "中雨", 65: "大雨",
           71: "小雪", 73: "中雪", 75: "大雪", 80: "阵雨", 81: "阵雨", 82: "强阵雨", 95: "雷暴"}
    code = d.get("weathercode")
    return {"source": "open-meteo", "city": "Shanghai", "temp_c": d["temperature"],
            "wind_kmh": d["windspeed"], "desc": WMO.get(code, f"code{code}")}

def wttr():
    d = fetch("https://wttr.in/Shanghai?format=j1", timeout=40)["current_condition"][0]
    return {"source": "wttr.in", "city": "Shanghai", "temp_c": d["temp_C"],
            "wind_kmh": d.get("windspeedKmph"), "desc": d["weatherDesc"][0]["value"]}

def main():
    last_err = None
    for fn in (open_meteo, open_meteo, wttr):
        try:
            return fn()
        except Exception as e:
            last_err = e
            time.sleep(2)
    return {"source": "none", "error": str(last_err)[:120]}

print(json.dumps(main(), ensure_ascii=False))
