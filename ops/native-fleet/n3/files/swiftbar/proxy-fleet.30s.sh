#!/bin/bash
# Fleet cache dispatch MUST precede configuration/API/background work.
fleet_cache_view() {
  /usr/bin/python3 -I -B - "$0" "swiftbar" "$@" <<'FLEETPY'
import pathlib, sys
try:
    script = pathlib.Path(sys.argv[1]).resolve(strict=True)
    directory = script.parent if script.parent.name == 'scripts' else script.parent.parent / 'scripts'
    import importlib.util
    for required in ('fleet_view.py', 'fleet_cache.py'):
        candidate = directory / required
        if not candidate.is_file() or candidate.is_symlink():
            raise ImportError('fixed helper unavailable')
    spec = importlib.util.spec_from_file_location('fleet_view', directory / 'fleet_view.py')
    fleet_view = importlib.util.module_from_spec(spec)
    exec(compile((directory / 'fleet_view.py').read_bytes(), str(directory / 'fleet_view.py'), 'exec'), fleet_view.__dict__)
    if not callable(fleet_view.main):
        raise ImportError('fixed helper invalid')
except (Exception, SystemExit):
    print('Fleet UNKNOWN · helper缺失或无效')
    raise SystemExit(2)
raise SystemExit(fleet_view.main(['--format', sys.argv[2]] + sys.argv[3:]))
FLEETPY
}
if [ "${1:-}" = "--fleet-cache-only" ]; then
  shift
  fleet_cache_view "$@"
  exit $?
fi
# SwiftBar: 代理资源总览 v2 (当前出口/地理/云服务器/节点/中继/流量/证书)
# <xbar.title>代理资源总览</xbar.title>
# 渲染只读本地状态文件 + 本地 clash API(毫秒级); 外网探测(出口地理)走后台缓存, 不阻塞
PY=/opt/homebrew/bin/python3
LOG="$HOME/.local/log"
REPO="$HOME/.config/clash/repo"
CONF="$HOME/.local/etc/clash-scripts.conf"

# ── 后台采集: 出口 IP + 地理(ip-api 一次拿全), 缓存 10 分钟, 不阻塞渲染 ──
GEOF="$LOG/exit-geo.json"
if [ ! -f "$GEOF" ] || [ $(( $(date +%s) - $(stat -f %m "$GEOF" 2>/dev/null || echo 0) )) -gt 600 ]; then
  ( ip=$(curl -s -m6 -x http://127.0.0.1:7890 https://api.ipify.org 2>/dev/null)
    [ -n "$ip" ] && curl -s -m6 -x http://127.0.0.1:7890 "http://ip-api.com/json/$ip?fields=query,country,countryCode,city,isp,as&lang=zh-CN" > "$GEOF.tmp" 2>/dev/null && mv "$GEOF.tmp" "$GEOF"
  ) &
fi

FLEET_HELPER_DIR=$(/usr/bin/python3 -I -B -c 'import pathlib,sys; print(pathlib.Path(sys.argv[1]).resolve().parent.parent / "scripts")' "$0")
"$PY" -I -B - "$LOG" "$REPO" "$CONF" "$FLEET_HELPER_DIR" << 'PYEOF'
import sys, os, json, datetime, re
yaml = None
try:
    import urllib.request
except Exception:
    urllib = None
LOG, REPO, CONF = sys.argv[1], sys.argv[2], sys.argv[3]
# Read the existing credential at runtime; never put it in argv or add a fallback.
SECRET = ""
try:
    with open(CONF) as _credential_file:
        _credential_match = re.search(r"\bBearer\s+([a-fA-F0-9]+)\b", _credential_file.read())
    if _credential_match:
        SECRET = _credential_match.group(1)
except (OSError, UnicodeError):
    pass

# ── 极客设计系统: 全局等宽 + 语义配色 + sparkline (2026-09-24 审美重构) ──
import builtins as _b
GREEN  = "#1e7a34,#30d158"      # 明/暗双值, 跟随系统外观(浅色取值加深提对比)
ORANGE = "#a04600,#ff9f0a"
RED    = "#c40010,#ff453a"
DIM    = "#48484a,#aeaeb2"      # 次要文字: 浅色深灰强对比
FAINT  = "#6e6e73,#8e8e93"      # 区块头/分隔
ACC, FG = "#005fcc,#64d2ff", None
_rp = _b.print; _first = [True]
def print(*a, **k):
    s = " ".join(str(x) for x in a)
    if _first[0]:                       # 菜单栏标题原样(带 sfcolor)
        _first[0] = False; return _rp(s, **k)
    if s == "---": return _rp(s, **k)
    s = s.replace("color=gray", "color=#48484a,#aeaeb2")   # 次要文字统一提对比(浅色模式)
    s = s.replace("color=#888", "color=#6e6e73,#8e8e93")   # 区块头
    s = s.replace("color=#0a84ff", "color=#005fcc,#64d2ff")# 强调蓝(浅色加深)
    add = []                            # 只补缺失参数, 避免覆盖行内 size/color
    if "font=" not in s: add.append("font=Menlo")
    if "size=" not in s: add.append("size=12.5")
    if add:
        s = (s + " " if "|" in s else s + " | ") + " ".join(add)
    return _rp(s, **k)
_SPARK = "▁▂▃▄▅▆▇█"
def spark(vals):
    vals = [v for v in vals if v is not None]
    if len(vals) < 2: return ""
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-9: return _SPARK[0] * len(vals)
    return "".join(_SPARK[min(7, int((v - lo) / (hi - lo) * 7))] for v in vals)
def dw(s):  # 显示宽度(CJK=2), 用于列对齐
    return sum(2 if ord(c) > 0x1100 and (0x2E80 <= ord(c) <= 0xA4CF or 0xAC00 <= ord(c) <= 0xD7A3
              or 0xF900 <= ord(c) <= 0xFAFF or 0xFF00 <= ord(c) <= 0xFF60 or ord(c) >= 0x1F000) else 1 for c in str(s))
def padr(s, n): s = str(s); return s + " " * max(0, n - dw(s))
def padl(s, n): s = str(s); return " " * max(0, n - dw(s)) + str(s)

def read(f):
    p = os.path.join(LOG, f)
    try: return open(p).read()
    except Exception: return ""

def states(f):
    d = {}
    for l in read(f).splitlines():
        if "|" in l:
            k, v = l.rsplit("|", 1); d[k] = v
    return d

def api(path):
    if not urllib or not SECRET: return None
    try:
        req = urllib.request.Request("http://127.0.0.1:9090"+path,
              headers={"Authorization": "Bearer "+SECRET})
        return json.load(urllib.request.urlopen(req, timeout=1.5))
    except Exception:
        return None

def flag(cc):
    if not cc or len(cc) != 2: return ""
    try: return "".join(chr(0x1F1E6 + ord(c.upper()) - 65) for c in cc)
    except Exception: return ""

def region_flag(region):
    r = region or ""
    if "家庭" in r or "本地" in r: return "🏠"
    if any(x in r for x in ["硅谷","美西","美国","洛杉矶","LA","US"]): return "🇺🇸"
    if any(x in r for x in ["北京","上海","国内","广州","深圳","杭州"]): return "🇨🇳"
    if "日本" in r or "东京" in r: return "🇯🇵"
    if "新加坡" in r: return "🇸🇬"
    if "香港" in r or "HK" in r: return "🇭🇰"
    return "🌐"

def barpct(p):
    # 8 格进度条
    n = max(0, min(8, round(p/12.5)))
    return "█"*n + "░"*(8-n)

nodes  = states("clash-node-states")
# All fleet counters and rows share this one validated cache document.
try:
    import pathlib
    directory = pathlib.Path(sys.argv[4])
    import importlib.util
    for required in ('fleet_view.py', 'fleet_cache.py'):
        candidate = directory / required
        if not candidate.is_file() or candidate.is_symlink():
            raise ImportError('fixed helper unavailable')
    spec = importlib.util.spec_from_file_location('fleet_view', directory / 'fleet_view.py')
    fleet_view = importlib.util.module_from_spec(spec)
    exec(compile((directory / 'fleet_view.py').read_bytes(), str(directory / 'fleet_view.py'), 'exec'), fleet_view.__dict__)
    try:
        yaml = fleet_view.load_yaml_module()
    except Exception:
        yaml = None
    load_document, render_fleet = fleet_view.load_document, fleet_view.render_fleet
    unknown_document, load_inventory_yaml, escaped = fleet_view.unknown_document, fleet_view.load_inventory_yaml, fleet_view.escaped
    try:
        fleet_document = load_document(os.path.join(LOG, 'fleet-states'),
            os.path.join(LOG, 'fleet-states.reasons.json'), os.path.join(LOG, 'fleet-metrics'),
            os.path.join(LOG, 'fleet-metrics.reasons.json'), policy_file=os.path.join(REPO, 'fleet.yaml'))
    except Exception:
        fleet_document = unknown_document()
    fleet_text = render_fleet(fleet_document, 'swiftbar', include_title=False)
except Exception:
    print('Fleet UNKNOWN · helper缺失或无效')
    raise SystemExit(2)

# 延迟趋势(clash-node-latency: epoch|name|secs) — 补性能退化盲区
lat = {}
for l in read("clash-node-latency").splitlines():
    p = l.split("|")
    if len(p) == 3:
        try: lat.setdefault(p[1], []).append(float(p[2]))
        except Exception: pass
def lat_now(name):
    xs = lat.get(name, [])
    return xs[-1] if xs else None
def lat_trend(name):
    """返回 '820ms →/↑变慢/↓变快' — 最新值 vs 前若干次均值"""
    xs = lat.get(name, [])
    if not xs: return ""
    cur = xs[-1]
    prev = xs[-6:-1]
    base = (sum(prev)/len(prev)) if prev else cur
    if   cur > base*1.3 and cur-base > 0.2: a = "↑变慢"
    elif cur < base*0.75 and base-cur > 0.2: a = "↓变快"
    else: a = "→稳定"
    return "%dms %s" % (int(cur*1000), a)

summ = ""
for l in reversed(read("clash-health.log").splitlines()):
    if "SUMMARY" in l: summ = l; break
def field(k):
    m = re.search(r"%s=(\S+)"%k, summ); return m.group(1) if m else "?"

# 维护中的机器(fleet.yaml maintenance) → 其节点为计划性 down, 不计入故障率
maint_prefixes = []
_fy0 = os.path.join(REPO, "fleet.yaml")
if yaml and os.path.exists(_fy0):
    try:
        for _m in yaml.safe_load(open(_fy0)).get("machines", []):
            if _m.get("maintenance"):
                if _m.get("node_prefix"):
                    maint_prefixes.append(_m["node_prefix"])
    except Exception: pass
maint_nodes = {n for n in nodes if any(p in n for p in maint_prefixes)}
real_nodes  = {n: v for n, v in nodes.items() if n not in maint_nodes}
node_up    = sum(1 for v in real_nodes.values() if v == "up")   # 只算非维护真节点
node_total = len(real_nodes)
maint_cnt  = len(maint_nodes)
fleet_up = fleet_document['summary']['healthy']
fleet_total = fleet_document['summary']['health_denominator']
fleet_count = '%d/%d' % (fleet_up, fleet_total) if fleet_total else 'UNKNOWN'
errors   = field("errors")

# 当前出口(本地 API) + 地理(后台缓存)
proxies = api("/proxies")
rules   = api("/rules")
now_smart = now_ai = now_bulk = None
if proxies:
    pd = proxies.get("proxies", {})
    now_smart = (pd.get("智能路由") or {}).get("now")
    now_ai    = (pd.get("AI服务") or {}).get("now")
    _bulk = pd.get("大流量") or {}
    if _bulk.get("type") == "LoadBalance":
        now_bulk = "⚖️ 负载均衡 · 轮询 %d 出口" % len(_bulk.get("all", []))
    else:
        now_bulk = _bulk.get("now")
geo = {}
try: geo = json.load(open(os.path.join(LOG,"exit-geo.json")))
except Exception: pass
# 当前场景(按运行时规则数猜)
scene = "?"
if rules:
    n = len(rules.get("rules", []))
    scene = {95:"主场 home", 86:"工作 work", 27:"回国 travel"}.get(n, "%d规则"%n)

# ══ 菜单栏标题 ══
cc = geo.get("countryCode","")
title_flag = flag(cc) or "🌐"
color = "red" if errors not in ("0","?") else ("orange" if node_up < max(1,node_total)//2 else "green")
fleet_summary = fleet_document['summary']
if fleet_summary.get('hard_failure'):
    color = 'red'
elif (not fleet_total or fleet_document.get('technical_errors') or
      any(fleet_summary.get(k) for k in ('unknown', 'stale', 'future'))):
    color = 'orange'
print("%s %s | sfcolor=%s" % (title_flag, fleet_count, color))
print("---")
print("代理总览 · 更新 %s | color=gray" % datetime.datetime.now().strftime("%H:%M"))
if not SECRET:
    print("⚠️ 本地控制 API 凭据未配置；仅显示已有缓存 | color=orange")
err_txt = "✅ 无异常" if errors in ("0","?") else "⚠️ errors=%s" % errors
_mtxt = (" · 维护 %d" % maint_cnt) if maint_cnt else ""
print("%s · 节点 %d/%d 可用%s · Fleet %s SSH成功 | color=gray" % (err_txt, node_up, node_total, _mtxt, fleet_count))
print("---")

# ══ 当前出口(最关注) ══
print("▎当前出口 | color=#888")
if now_smart:
    _lt = lat_trend(now_smart)
    print("🌐 走: %s%s | color=#0a84ff" % (now_smart, ("  ⏱ "+_lt) if _lt else ""))
if geo.get("query"):
    loc = "%s %s·%s" % (flag(cc), geo.get("country",""), geo.get("city",""))
    print("📍 %s  %s" % (geo["query"], loc))
    asn = geo.get("as","") or geo.get("isp","")
    if asn: print("🏢 %s | color=gray" % asn[:42])
else:
    print("📍 出口地理: 探测中… | color=gray")
print("🎬 场景: %s | color=gray" % scene)
if now_ai:   print("-- AI服务 → %s" % now_ai)
if now_bulk: print("-- 大流量 → %s" % now_bulk)
print("---")

# ══ 关键链路 ══
print("▎关键链路 | color=#888")
def linrow(items):
    seg=[]
    for name,val in items:
        good = val in ("204","200","up","ok","403","302")
        seg.append("%s %s" % ("🟢" if good else "🔴", name))
    return seg
row1 = [("Claude",field("claude")),("ChatGPT",field("chatgpt")),("Google",field("google"))]
row2 = [("Reality",field("reality")),("derper",field("derper")),("STUN",field("stun"))]
# 逐条(带值), 异常置顶醒目
allsvc = row1+row2
bad = [(n,v) for n,v in allsvc if v not in ("204","200","up","ok","403","302")]
ok  = [(n,v) for n,v in allsvc if (n,v) not in bad]
for n,v in bad:
    print("🔴 %s: %s ← 异常 | color=red" % (n,v))
print("🟢 " + " · ".join("%s %s" % (n,v) for n,v in ok) + " | color=gray")
# 猎豹本地 socks5: 可选兜底(本地 app), 未开=正常, 不算故障
_lb = field("socks5")
_lbup = _lb in ("204","200","up","ok")
print("🗄 备用 猎豹-SOCKS5: %s | color=gray" % ("🟢 可用(其他全挂时可切)" if _lbup else "⚪️ 未开 · 需要时启动猎豹 app"))
print("---")

# ══ Fleet unified observation menu ══
for fleet_line in fleet_text.splitlines():
    print(fleet_line)
# Explicit user-click SSH actions are registration metadata, not observations.
# A restricted alias cannot become an option, shell fragment, or menu argument.
try:
    click_inventory = load_inventory_yaml(os.path.join(REPO, 'fleet.yaml'))
    print("Fleet · 手动SSH（点击执行，不代表当前可达）")
    for item in click_inventory:
        alias = item['alias']
        if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}', alias):
            label = escaped('%s · %s (%s)' % (item['id'], alias, item['address']), 'swiftbar')
            print("-- 🖥 SSH %s | bash=/usr/bin/ssh param1=%s terminal=true refresh=false" % (label, alias))
        elif alias != '—':
            print("-- UNKNOWN · 登记SSH别名无效")
except Exception:
    print("Fleet UNKNOWN · 登记元数据不可验证，手动SSH菜单不可用")
print("---")

# ══ 中继 (Tailscale DERP) ══
print("▎中继 DERP | color=#888")
derp_ok = field("derper") in ("204","200","ok","up")
print("%s 上海 900 · derp.fshwjw.top:8443" % ("🟢" if derp_ok else "🔴"))
print("🟢 北京 901 · derp-bj.fshwjw.top:8443 (南北双中继)")
print("---")

# ══ 代理节点(家族) ══ 维护中节点单列, 不算故障
print("▎代理节点 %d/%d%s | color=#888" % (node_up, node_total, (" · 维护 %d" % maint_cnt) if maint_cnt else ""))
fam = {}
for name, st in real_nodes.items():   # 家族统计只含真节点
    key = ("搬瓦工" if "搬瓦工" in name else "阿里" if "阿里" in name else "GCP" if "GCP" in name
           else "腾讯" if "腾讯" in name else "猎豹" if "猎豹" in name else "其他")
    fam.setdefault(key,[0,0]); fam[key][0]+=(st=="up"); fam[key][1]+=1
dead = node_total - node_up   # 真故障(不含维护)
for k,(u,t) in sorted(fam.items()):
    if k == "猎豹" and u == 0:
        mk = "⚪️"
    else:
        mk = "🟢" if u==t else ("🟡" if u else "🔴")
    print("%s %s %d/%d | color=gray" % (mk,k,u,t))
if dead:
    print("💀 %d 个节点掉线(真故障) | color=orange" % dead)
if maint_cnt:
    print("🔧 %d 个节点维护中(计划性, 不计故障) | color=gray" % maint_cnt)
print("---")

# ══ 节点延迟(近采 + sparkline 趋势, 补性能退化盲区) ══
_lrank = sorted(((lat_now(n), n) for n in lat if lat_now(n) is not None), key=lambda x: x[0])
if _lrank:
    _fast_ms, _fast_n = int(_lrank[0][0]*1000), _lrank[0][1]
    _slow = [n for s,n in _lrank if s*1000 >= 2000]   # ≥2s 视为慢
    _htxt = "最快 %s %dms" % (_fast_n, _fast_ms) + ("  ·  %d个≥2s" % len(_slow) if _slow else "")
    print("▏节点延迟 · %s | color=%s size=11" % (_htxt, FAINT))
    for secs, name in _lrank:
        ms = int(secs*1000)
        c = RED if ms>=2000 else (ORANGE if ms>=1200 else GREEN)
        sp = padr(spark(lat.get(name, [])[-12:]), 12)
        arr = {"↑变慢":"▲","↓变快":"▼"}.get((lat_trend(name).split(" ",1)+[""])[1], "")
        print("-- %s  %s %s %s | color=%s" % (padl("%dms"%ms, 6), sp, padr(name,22), arr, c))
    print("---")

# ══ 流量 ══
tcsv = os.path.join(LOG,"clash-traffic.csv")
if os.path.exists(tcsv):
    import csv
    rows = [r for r in csv.reader(open(tcsv)) if len(r)>5 and r[0][:1].isdigit()]
    def norm(ts): return ts.replace("_"," ")[:10]  # YYYY-MM-DD
    today = datetime.date.today().strftime("%Y-%m-%d")
    month = today[:7]
    tr = [r for r in rows if norm(r[0])==today]
    mr = [r for r in rows if norm(r[0]).startswith(month)]
    print("▎流量 | color=#888")
    def span(rs):
        # 只累加正增量, 躲开 mihomo 重启计数器归零导致的负值
        if not rs: return 0,0
        up=dn=0; pu=int(rs[0][3]); pd=int(rs[0][4])
        for r in rs[1:]:
            cu,cd = int(r[3]), int(r[4])
            if cu>=pu: up+=cu-pu
            if cd>=pd: dn+=cd-pd
            pu,pd = cu,cd
        return up,dn
    def gb(mb): return "%.1fGB"%(mb/1024) if mb>=1024 else "%dMB"%mb
    tu,td = span(tr); mu,md = span(mr)
    print("今日  ↑%s  ↓%s | color=gray" % (gb(tu),gb(td)))
    print("本月  ↑%s  ↓%s | color=gray" % (gb(mu),gb(md)))
    print("---")

# ══ 带宽守护 (clash_speed.py, 2026-10-06) ══
try:
    sp = json.load(open(os.path.expanduser("~/.local/state/clash-speed.json")))
except Exception:
    sp = {}
if sp.get("nodes"):
    last = sp.get("last") or {}
    ago = int((datetime.datetime.now().timestamp() - last.get("ts", 0)) / 60)
    parked = set(sp.get("auto_parked") or [])
    try:
        manual = {e.get("name") for e in (yaml.safe_load(open(os.path.join(REPO, "ssot/settings.yaml"))) or {}).get("parked", []) if e.get("name")} if yaml else set()
    except Exception:
        manual = set()
    print("▎带宽守护 · %s %d 分钟前 · 自动停用 %d | color=#888" % ({"sweep": "全量", "active": "在用"}.get(last.get("mode"), "?"), ago, len(parked)))
    if sp.get("network_degraded"):
        print("⚠️ 最近一轮全部节点低速: 判为本地网络问题(未调整节点) | color=orange")
    active_ssot_nodes = set()
    try:
        nodes_yaml = yaml.safe_load(open(os.path.join(REPO, "ssot/nodes.yaml"))) or {}
        active_ssot_nodes = set(nodes_yaml.keys())
    except Exception:
        pass
    rows = []
    for n, h in sp["nodes"].items():
        if active_ssot_nodes and n not in active_ssot_nodes:
            continue
        if h:
            rows.append((h[-1][1], n, [v for _, v in h]))
    for v, n, hist in sorted(rows, key=lambda r: -r[0])[:14]:
        mk = "🅿" if n in parked else ("⏸" if n in manual else ("🟢" if v >= 6 else ("🟡" if v >= 3 else ("🔴" if v < 0.5 else "⚪"))))
        print("%s %s %5.1f Mbps %s | color=gray font=Menlo size=11" % (mk, padr(n, 26), v, spark(hist[-8:])))
    print("--🅿 自动停用 · ⏸ 手动停用(被墙/握手失败, 见 ssot/settings.yaml) | color=gray")
    if parked:
        print("--自动停用(连续两次 <3Mbps; 连续两次 ≥6Mbps 自动恢复) | color=gray")
        for n in sorted(parked):
            print("--🅿 %s | color=gray" % n)
    print("---")
    lan = sp.get("lan") or {}
    r, a = lan.get("router"), lan.get("ap")
    if r:
        via_ap = bool(a and a["min"] + 2 < r["min"])
        print("▎本地链路 · %s | color=#888" % ("经卧室 AP(无线回程)" if via_ap else "直连主路由"))
        print("主路由 %.0f/%.0f/%.0fms (最小/均/最大) | color=gray font=Menlo size=11" % (r["min"], r["avg"], r["max"]))
        if a:
            print("AP     %.0f/%.0f/%.0fms | color=gray font=Menlo size=11" % (a["min"], a["avg"], a["max"]))
        if via_ap:
            print("--卧室经 AP 无线回程, 实测上限约 170Mbps; 客厅直连主路由更快 | color=gray")
        if r["avg"] > 30:
            print("--⚠️ 到路由器平均 >30ms: 可能有大流量下载占满带宽(查 nettop)或 Wi-Fi 拥塞 | color=orange")
        print("---")

# ══ 搬瓦工配额 ══
bwg = read("bwg-usage-state").strip()
if bwg:
    print("▎搬瓦工配额 | color=#888")
    for l in bwg.splitlines():
        if "|" in l:
            name,pct = l.rsplit("|",1)
            try: p=float(pct)
            except: p=0
            mk = "🟢" if p<70 else ("🟡" if p<90 else "🔴")
            print("%s %s %s %s%% | color=gray" % (mk,name,barpct(p),pct))
    # 周检 (bwg-maint.sh, 每周一 09:37)
    mt = read("bwg-maint-state").strip()
    for l in mt.splitlines():
        h, _, rest = l.partition("|")
        if rest == "unreachable":
            print("🔴 %s SSH 不可达 | color=orange" % h); continue
        kv = dict(x.split("=", 1) for x in rest.split("|") if "=" in x)
        bad = ("inactive" in kv.get("svc", "") or "failed" in kv.get("svc", "") or kv.get("reboot") == "yes"
               or int(kv.get("disk", 0) or 0) >= 80 or kv.get("auto") != "enabled")
        print("%s %s 服务%s · 磁盘 %s%% · %s · 运行 %s | color=gray" % (
            "🟠" if bad else "🟢", h, kv.get("svc", ""), kv.get("disk", "?"),
            "待重启" if kv.get("reboot") == "yes" else "自动安全更新" + ("✓" if kv.get("auto") == "enabled" else "✗"), kv.get("up", "?")))
    print("--立即体检 | bash=%s/.local/bin/bwg-maint.sh terminal=false refresh=true" % os.path.expanduser("~"))
    print("---")

# ══ 证书 ══
cert = read("clash-cert-state").strip()
if cert:
    print("▎证书 | color=#888")
    for tok in cert.split():
        if ":" in tok:
            nm,stt = tok.rsplit(":",1)
            print("%s %s | color=gray" % ("🟢" if stt=="OK" else "🔴", nm))
    print("---")
PYEOF
N3_FLEET_EXIT_STATUS=$?

# ══ 操作 ══
echo "▎操作 | color=#888"
echo "🎬 切场景: 主场 | bash=$REPO/scripts/clash-profile.sh param1=config terminal=false refresh=true"
echo "🎬 切场景: 工作 | bash=$REPO/scripts/clash-profile.sh param1=work terminal=false refresh=true"
echo "🎬 切场景: 回国 | bash=$REPO/scripts/clash-profile.sh param1=travel terminal=false refresh=true"
echo "🔄 刷新面板 | refresh=true"
echo "⚡ 立即全量测速(后台, 约 1 分钟) | bash=/opt/homebrew/bin/python3 param1=$HOME/.local/bin/clash-speed param2=sweep terminal=false refresh=true"
echo "📈 带宽守护日志 | bash=/usr/bin/open param1=-t param2=$HOME/.local/log/clash-speed.log terminal=false refresh=false"
echo "📋 节点全表(终端) | bash=$REPO/scripts/check-nodes.sh param1=--ip terminal=true refresh=false"
echo "📊 完整看板(终端) | bash=$HOME/.local/bin/clash-dashboard.sh terminal=true refresh=false"
echo "📁 SSOT 仓库 | bash=/usr/bin/open param1=$REPO terminal=false refresh=false"
exit "$N3_FLEET_EXIT_STATUS"
