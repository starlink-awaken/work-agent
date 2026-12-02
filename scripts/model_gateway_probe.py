#!/usr/bin/env python3
"""模型/网关层只读探针：回答「同一台机器上的同一个模型名，到底落到哪台物理机」。

**这是 §4.1 模型角度的第一个只读探针** —— 该角度此前**一个读数都没有**
（§5.13 自审实测出的 4 个缺口之一，补齐顺序 §4.5 → **§4.1** → §4.4 → §4.8）。

§4.1 原来的两句结论都**不可复跑**：

  * 「mini 与 MBP **共用同一把** `AETHERFORGE_API_KEY`」—— 一次性人工盘点
  * 「路由表 200 条，分布是 `ENG-LMSTUDIO-MACBOOKPRO` 79 / `Y7000P` 79 /
    `MACMINI` 1」—— 同一个模型名背后是**三台不同的机器**

而第一句是**安全项**：共用一把 key 意味着**任何一台机器泄露就等于两台都泄露**，
且无法从服务端区分调用来源。

## 三处必须分开的读数（这一轮反复出现的病）

| 读数 | 「读不到」长什么样 | 「真的是共用」长什么样 |
|---|---|---|
| Keychain 里的 key | `UNREADABLE`（**锁着**／无 GUI 会话）⇒ **读不到 ≠ 没有** | — |
| 运行进程 env 的 key | 进程没起 ⇒ `ABSENT` | 两台指纹**逐字相同** ⇒ 共用 |
| 路由落点 | `route_table` 读不到 | 模型**确有多个 placement** ⇒ 落点由谁定要看清 |

**MBP 就是这个病的活样本**：它的 Keychain 条目**存在**，但在 SSH 上下文里
`security find-generic-password -w` **返回空**（keychain 锁着）——
只看这一处会得出「MBP 没有 key」的**错误结论**；
而**运行进程 env 里的指纹与 mini 完全相同**，这才是证据。

## 两个模式（CI 能跑的前提）

* `--mode offline`（默认）—— **只读本机**声明与运行态，**不发任何网络请求**。
  CI 跑这个：GitHub runner 上既没有网关进程也没有 omlxc 路由表，
  拿「没读到」判「共用 key」是**假红**。
* `--mode fleet` —— 加测**推理端点**（各后端的 `/v1/models`）。
* `--peer <alias>` —— 加测**对机**（经 ssh，只读同一份采集脚本）。

**只读**：只发 `GET`、只读文件与进程表、**只输出 key 的指纹**；
**不写任何文件**、**不碰任何密钥明文**、**不改任何配置**。

用法：
    python3 scripts/model_gateway_probe.py                        # 离线声明对账（CI 用）
    python3 scripts/model_gateway_probe.py --mode fleet            # 加测推理端点
    python3 scripts/model_gateway_probe.py --peer mbp              # 加测对机
    python3 scripts/model_gateway_probe.py --json
    python3 scripts/model_gateway_probe.py --fail-on-config-drift        # 退出码 2
    python3 scripts/model_gateway_probe.py --peer mbp --fail-on-shared-key      # 退出码 3
    python3 scripts/model_gateway_probe.py --fail-on-route-ambiguity          # 退出码 4

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-config-drift` 且声明与实测自相矛盾；
3 = `--fail-on-shared-key` 且两台网关**共用同一把 key**（安全项）；
4 = `--fail-on-route-ambiguity` 且有模型存在**多个落点**。
5 = `--fail-on-declaration-drift` 且本机专属的方案声明与读数不一致。
"""
from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import json
import os
import re
import subprocess
import sys
from urllib.parse import urlsplit

# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _plist_reader as _pr  # noqa: E402  —— §5.150 launchd plist 读法的唯一真源
from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

# ⚠⚠⚥⚠▣⚠▣ **§5.114：外部读必须有界** ——
#   ⚠ **实测（2026-10-27 · MBP · `/Volumes/Model`）**：
#   ⚠ `os.listdir` ⇒ **6 秒后抛 `InterruptedError [Errno 4]`**
#   ⇒ ⇒ ⚠ **45 个模型目录 × 6 秒 ≈ 240 秒** ⇒ ⇒ ⚠ **整个探针被拖死**
#   ⇒ ⇒ ✅ **⇒ 远端盘点自带【截止时间】＋ 本地侧有界地等它**
#   ⚠⚠⚥ **共享实现，唯一一份字节**（§5.113）
import _bounded_read as _br  # noqa: E402  —— §5.114 的唯一真源
from _provenance import measured_from, machine_id  # noqa: E402  —— §5.62 键名只许是时间戳

DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORTS_CONFIG = 'config/ports.json'
GATEWAY_LABEL = 'com.aetherforge.gateway'
PLIST_REL = '~/Library/LaunchAgents/%s.plist' % GATEWAY_LABEL
GUARD_REL = '~/.local/bin/aetherforge-gw-guard'
OMLXC_CONFIG_REL = '~/.config/omlxc/config.toml'
KEYCHAIN_SERVICE = 'aetherforge-gateway'
GATEWAY_PROCESS_HINT = 'llm_gateway.openai_proxy'
DEFAULT_PEER = 'mbp'
DEFAULT_MODE = 'offline'
FINGERPRINT_LEN = 16

# ── 采集脚本（同一份，本机与对机共用） ─────────────────────────────
# ⚠ 必须**自包含**（只用标准库）、**只输出 JSON**、**绝不输出密钥明文**。
# ⚠ 走 stdin 传给远端 —— 不能走命令行：远端 zsh 会把 `[...]` 当 glob 展开。
COLLECT_SCRIPT = r'''
import hashlib, json, os, re, socket, subprocess, sys

PLIST = os.path.expanduser("~/Library/LaunchAgents/com.aetherforge.gateway.plist")
GUARD = os.path.expanduser("~/.local/bin/aetherforge-gw-guard")
TOML = os.path.expanduser("~/.config/omlxc/config.toml")
SECRET_HINTS = ("KEY", "TOKEN", "SECRET", "PASSWORD", "CREDENTIAL")


def fp(value):
    s = "" if value is None else str(value)
    return {"fingerprint_sha256_%d" % FINGERPRINT: hashlib.sha256(s.encode()).hexdigest()[:FINGERPRINT],
            "length": len(s), "empty": s == ""}


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return p.returncode, p.stdout or "", p.stderr or ""
    except (OSError, subprocess.SubprocessError) as exc:
        return 255, "", str(exc)


def parse_plist():
    # ⚠⚠⚥⚠▣ **§5.150：读法走共享那份**（⚠ 唯一真源 ⇒ ⇒ 不许各处自己读）
    read = _pr.read_plist(PLIST)
    if read.get("state") == "MISSING":
        return {"state": "ABSENT", "path": PLIST}
    if read.get("state") != "OK":
        return {"state": "READ_ERROR", "path": PLIST,
                "error": read.get("error") or "READ_ERROR"}
    d = read.get("data")
    env = d.get("EnvironmentVariables") or {}
    safe = {}
    for k, v in sorted(env.items()):
        if any(h in k.upper() for h in SECRET_HINTS):
            safe[k] = fp(v)
        else:
            safe[k] = v
    return {"state": "READ", "path": PLIST, "label": d.get("Label"),
            "program_arguments": d.get("ProgramArguments"),
            "env": safe}


def parse_guard():
    text = read(GUARD)
    if text is None:
        return {"state": "ABSENT", "path": GUARD}
    hardcoded = False
    keychain_backed = False
    services = []
    for line in text.splitlines():
        if "AETHERFORGE_API_KEY" not in line:
            continue
        if "find-generic-password" in line:
            keychain_backed = True
            m = re.search(r"find-generic-password\s+-s\s+(\S+)", line)
            if m:
                services.append(m.group(1))
            continue
        m = re.match(r"\s*(?:export\s+)?AETHERFORGE_API_KEY\s*=\s*(.+)", line)
        if m:
            rhs = m.group(1).strip()
            if rhs.startswith(('"$(', '"${', "'$(", "'${", "$(" , "${")):
                continue
            if rhs in ('""', "''", '"" #'):
                continue
            hardcoded = True
    return {"state": "READ", "path": GUARD, "hardcoded_key": hardcoded,
            "keychain_backed": keychain_backed,
            "keychain_services": sorted(set(services))}


def gateway_processes():
    rc, out, _e = run(["ps", "-eo", "pid=,command="])
    procs = []
    for line in out.splitlines():
        if GATEWAY_HINT not in line:
            continue
        line = line.strip()
        if not line:
            continue
        pid_s = line.split(None, 1)[0]
        try:
            pid = int(pid_s)
        except ValueError:
            continue
        procs.append({"pid": pid, "cmd": line.split(None, 1)[1][:200]})
    # 监听端口：一次 lsof，按 PID 归并
    ports = {}
    rc, out, _e = run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"])
    for line in out.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 9:
            continue
        try:
            pid = int(parts[1])
        except ValueError:
            continue
        addr = parts[8]
        port = None
        if ":" in addr:
            try:
                port = int(addr.rsplit(":", 1)[1])
            except ValueError:
                port = None
        if port is None:
            continue
        ports.setdefault(pid, []).append(port)
    for p in procs:
        p["listen_ports"] = sorted(set(ports.get(p["pid"], [])))
    return procs


def process_env_fingerprint(pid):
    """运行进程 env 里的 key → **只出指纹**。"""
    rc, out, _e = run(["ps", "eww", "-p", str(pid)])
    if rc != 0 or not out:
        return {"state": "UNREADABLE", "detail": "ps 读不到进程 env"}
    for token in out.split():
        if token.startswith("AETHERFORGE_API_KEY="):
            value = token.split("=", 1)[1]
            rec = fp(value)
            rec["state"] = "READ"
            return rec
    return {"state": "ABSENT", "detail": "进程 env 里没有 AETHERFORGE_API_KEY"}


def process_env_value(pid, name):
    rc, out, _e = run(["ps", "eww", "-p", str(pid)])
    if rc != 0:
        return None
    for token in out.split():
        if token.startswith(name + "="):
            return token.split("=", 1)[1]
    return None


def keychain_fingerprint():
    rc, out, err = run(["security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-w"])
    if rc != 0:
        low = (err or "").lower()
        if "could not find" in low or "unable to find" in low:
            return {"state": "ABSENT"}
        return {"state": "UNREADABLE", "detail": (err or "").strip()[:120] or "security 返回非零"}
    value = out.strip()
    if not value:
        return {"state": "UNREADABLE", "detail": "条目存在但返回空（keychain 锁着／无交互会话）"}
    rec = fp(value)
    rec["state"] = "READ"
    return rec


out = {"host": socket.gethostname()}
out["launchd"] = parse_plist()
out["guard"] = parse_guard()
procs = gateway_processes()
out["gateway_processes"] = procs
primary = procs[0] if procs else None
out["key_fingerprints"] = {
    "process_env": process_env_fingerprint(primary["pid"]) if primary else {"state": "NO_PROCESS"},
    "keychain": keychain_fingerprint(),
}
declared_mode = ((out["launchd"].get("env") or {}).get("AETHERFORGE_OMLXC_MODE")
                 if out["launchd"].get("state") == "READ" else None)
actual_mode = process_env_value(primary["pid"], "AETHERFORGE_OMLXC_MODE") if primary else None
out["omlx_mode"] = {"declared": declared_mode, "actual": actual_mode}
print(json.dumps(out, ensure_ascii=False))
'''


ROUTE_SCRIPT = r'''
import json, os, socket, sys
try:
    import tomllib
except ImportError:
    print(json.dumps({"state": "NO_TOMLLIB"}))
    sys.exit(0)


def _local_addresses():
    """本机的**唯一地址**（非回环）—— 只读、纯标准库优先。

    ⚠⚠ **回环地址不是身份**（推广规则第一百五十七版，§5.72）：
    每台机器都有 `127.0.0.1` ⇒ 只有**非回环地址**才能证明「这是哪台机器」。
    ⇒ 这一层是「第四类盲区 `WRONG_TARGET`」能判定的**前提**。
    ⚠ **只读**：ioctl `SIOCGIFADDR` 与 `ifconfig`/`ip addr` 都只是**读**接口地址。

    ⚠⚠⚠ **三种取法都要有**（§5.72 实测踩出来的）：
    ① **ioctl `SIOCGIFADDR`** —— 纯标准库，但**在 macOS 的 POINTOPOINT 接口上取不到**；
    ② **`ifconfig`** —— macOS/BSD 有，但**tailscale 的 utun 接口要靠它**才看得见
       （实测 mini 的 tailscale IP `100.64.110.118` 就在 `utun6` 上，
        `SIOCGIFADDR` 对它**返回失败**）；
    ③ **`ip -o -4 addr`** —— Linux 用。
    ⇒ ⇒ **只留一种 ⇒ 在另一类机器上必然「读不到」** ⇒ 而「读不到」会让
    **整层变成不可判** ⇒ ⇒ **一次读不全就等于没读**（推广规则第六十三版）。
    """
    found = set()
    # ① ioctl
    try:
        import fcntl, struct
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            for _idx, ifname in socket.if_nameindex():
                try:
                    packed = struct.pack('256s', ifname[:15].encode())
                    raw = fcntl.ioctl(sock.fileno(), 0x8915, packed)[20:24]
                    found.add(socket.inet_ntoa(raw))
                except OSError:
                    continue
        finally:
            sock.close()
    except Exception:
        pass
    # ② ifconfig（macOS / BSD）
    try:
        import subprocess
        out = subprocess.run(['ifconfig'], capture_output=True, text=True,
                             timeout=10).stdout
        for line in out.splitlines():
            parts = line.strip().split()
            if len(parts) >= 2 and parts[0] == 'inet':
                found.add(parts[1])
    except Exception:
        pass
    # ③ ip -o -4 addr（Linux）
    try:
        import subprocess
        out = subprocess.run(['ip', '-o', '-4', 'addr', 'show'],
                             capture_output=True, text=True, timeout=10).stdout
        for line in out.splitlines():
            parts = line.split()
            if 'inet' in parts:
                idx = parts.index('inet')
                if idx + 1 < len(parts):
                    found.add(parts[idx + 1].split('/')[0])
    except Exception:
        pass
    # ④ 解析主机名
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.add(info[4][0])
    except Exception:
        pass
    return sorted(a for a in found if not a.startswith("127."))


PATH = os.path.expanduser(__PATH__)
try:
    with open(PATH, "rb") as fh:
        d = tomllib.load(fh)
except FileNotFoundError:
    print(json.dumps({"state": "ABSENT", "path": PATH}))
    sys.exit(0)
except Exception as exc:
    print(json.dumps({"state": "READ_ERROR", "path": PATH,
                      "error": type(exc).__name__}))
    sys.exit(0)
backends = {}
for b in d.get("backends") or []:
    if isinstance(b, dict) and b.get("id"):
        backends[b["id"]] = b
per_backend = {}
model_backends = {}
for pl in d.get("placements") or []:
    if not isinstance(pl, dict):
        continue
    bid = pl.get("backend_id")
    b = backends.get(bid, {})
    key = "%s|%s" % (b.get("node_id") or bid, b.get("base_url") or "?")
    per_backend[key] = per_backend.get(key, 0) + 1
    model_backends.setdefault(pl.get("model_id"), set()).add(bid)
multi = {}
for mid, bids in model_backends.items():
    if len(bids) > 1:
        multi[mid] = sorted(b for b in bids if b)
# 逐条落点明细 —— 「声明的落点真在它声明的端点上」这一层的核对依据。
# 每条落点必须带上：**后端面模型名**（backend_model_id，后端真正认的名字）、
# **它声明的端点**（base_url）与**后端是否存在**（backend_known）。
# 少了 backend_model_id 就只能拿路由层面的 model_id 去比，那是两个不同的名字空间。
model_ids = []
for m in (d.get("models") or []):
    if isinstance(m, dict) and m.get("id"):
        model_ids.append(m["id"])
placements_detail = []
for pl in (d.get("placements") or []):
    if not isinstance(pl, dict):
        continue
    bid = pl.get("backend_id")
    b = backends.get(bid, {}) if bid else {}
    placements_detail.append({
        "placement_id": pl.get("id"),
        "model_id": pl.get("model_id"),
        "backend_id": bid,
        "backend_model_id": pl.get("backend_model_id"),
        "base_url": b.get("base_url"),
        "node_id": b.get("node_id"),
        "backend_known": bool(bid) and bid in backends,
        # ⚠⚠⚠ **§5.73：上下文承诺层需要这两个字段** ——
        #   `context_limit` = **人为的刻意收紧**（配置里的声明值）
        #   `backend_kind` = 后端类型（决定「客户端能不能控制上下文」）
        # ⇒ 少了 `context_limit` ⇒ 承诺层**整层不可判**（而不是「没声明」）。
        "context_limit": pl.get("context_limit"),
        "backend_kind": b.get("kind"),
    })
pol = d.get("policies") or {}
# ⚠ **哪些键是「模型名」、哪些是「档位名」，必须分清楚** ——
#   `presets` 的**键**（dev/coding/chat…）是**档位名**，不是模型名；
#   `presets` 的**值**才是模型名；
#   `fallbacks` 的**键和值都是**模型名；
#   `resident_models` 是模型名；
#   `ollama_fallbacks` 属于 **ollama 的名字空间**（`qwen3.5:9b` 之类），
#   **不能拿 LM Studio 的 models 表去查** ⇒ 单列、不参与核对。
policy_refs = {}
presets = pol.get("presets") or {}
if isinstance(presets, dict):
    vals = []
    for item in presets.values():
        if isinstance(item, list):
            vals.extend(str(x) for x in item)
        elif isinstance(item, str):
            vals.append(item)
    policy_refs["presets_values"] = sorted(set(v for v in vals if v))
    policy_refs["presets_keys_not_models"] = sorted(str(k) for k in presets)
fb = pol.get("fallbacks") or {}
if isinstance(fb, dict):
    policy_refs["fallbacks_keys"] = sorted(str(k) for k in fb)
    policy_refs["fallbacks_values"] = sorted(set(str(v) for v in fb.values() if v))
res = pol.get("resident_models") or []
if isinstance(res, list):
    policy_refs["resident_models"] = sorted(set(str(x) for x in res if x))
ofb = pol.get("ollama_fallbacks") or {}
if isinstance(ofb, dict):
    policy_refs["ollama_fallbacks_other_namespace"] = sorted(
        set([str(k) for k in ofb] + [str(v) for v in ofb.values() if v]))
print(json.dumps({
    "state": "READ",
    "path": PATH,
    "policy_refs": policy_refs,
    "memory_free_percent_floor": pol.get("memory_free_percent_floor"),
    "idle_ttl_seconds": pol.get("idle_ttl_seconds"),
    "models": len(d.get("models") or []),
    "placements": len(d.get("placements") or []),
    "backends": len(d.get("backends") or []),
    "placements_per_backend": per_backend,
    "multi_placement_models": multi,
    "multi_placement_count": len(multi),
    "backend_endpoints": sorted({b.get("base_url") for b in backends.values()
                                 if b.get("base_url")}),
    "backend_list": [{"id": b.get("id"), "node_id": b.get("node_id"),
                      "base_url": b.get("base_url"),
                      # ⚠ **kind ＋ 有没有控制通道**（§5.48）——
                      #   「这个后端的按需加载能不能走通」**取决于它是什么 kind**：
                      #   `lm_studio` / `lm_link` 的 `lms load` **必须有控制通道**，
                      #   而控制通道**有两种**（§5.69 的 E4 · §5.72 补）：
                      #   ① **SSH**（`control_endpoint`）—— 远端后端用；
                      #   ② **本地**（`lms_executable` ＋ 回环 `base_url`）—— 本机后端用，
                      #      **不开 SSH**（`composition.py:425` 早就约定「loopback ⇒ 不用 SSH」）。
                      #   （`adapters/lmstudio.py:802` `_run_control` → `_ssh_argv:277-283`
                      #     无 ssh_target ⇒ 抛 UNSUPPORTED），
                      #   而 `omlx_app` / `ollama` 走各自后端 API ⇒ **不需要控制通道**。
                      # ⇒ 只有「装了没加载」＋「这个后端按需加载走不通」才是**矛盾**而非缺口。
                      # ⚠ **只带存在性，不带 SSH 目标串**（那里面有 host+user）。
                      # ⚠⚠⚠ **§5.72 的假红就在这里**：只认 SSH ⇒ **本机那批落点被误判成
                      #   「永远用不上」** ⇒ 实测 MBP 上 **7 条**（`127.0.0.1:1234`）
                      #   ⇒ 而 §5.69 已实测它们**能真冷启动**（HTTP 200 / 14 秒）。
                      "kind": b.get("kind"),
                      "control_endpoint": bool(b.get("control_endpoint")),
                      # ⚠ **本地控制**（§5.69）：`lms_executable` 存在 **且 是绝对路径** ——
                      #   绝对路径是**硬前提**：launchd 的 `PATH` 不含 `~/.local/bin`
                      #   ⇒ 相对路径在守护进程里**根本找不到 `lms`** ⇒ 判「有」就是**假绿**。
                      "lms_executable_present": bool(b.get("lms_executable")),
                      "lms_executable_absolute": bool(
                          isinstance(b.get("lms_executable"), str)
                          and b.get("lms_executable").startswith("/"))}
                     for b in backends.values()],
    # ⚠⚠ **节点声明的地址**（§5.72）——
    #   「落点挂在哪个节点下」＋「那个节点声明了哪些地址」⇒
    #   才能判断**回环后端是不是挂错了节点**（第四类盲区 `WRONG_TARGET`）。
    "node_addresses": {n.get("id"): list(n.get("addresses") or [])
                       for n in (d.get("nodes") or [])
                       if isinstance(n, dict) and n.get("id")},
    # ⚠⚠ **本机的唯一地址**（非回环）—— §5.72：
    #   **回环不是身份** ⇒ 只有非回环地址才能证明「这是哪台机器」。
    "local_addresses": _local_addresses(),
    "model_ids": model_ids,
    "placements_detail": placements_detail,
}, ensure_ascii=False))
'''


MODEL_STORE_SCRIPT = r'''
import json, os, subprocess, sys, time

# ⚠⚠⚥⚠▣ **模式**（⚠ **元数据与盘点必须能分开跑**）——
#   ⚠ `meta` —— 只读 `lms ls` ＋ 索引路径存在性（⚠ 实测 0.1 秒）
#   ⚠ `scan` —— 只做**文件系统盘点**（⚠ 实测 MBP 上要 240 秒 ⇒ 必须有截止时间）
#   ⚠ `both` —— 两者都做（⚠ 保留旧行为；⚠ 截止时间照样生效）
MODE = (sys.argv[1] if len(sys.argv) > 1 else "both")

LMS = os.path.expanduser(__LMS__)
SETTINGS = os.path.expanduser(__SETTINGS__)
SCAN_DEPTH = int(__DEPTH__)
# ⚠ **盘点的截止时间（秒）**（⚠ 由本地侧注入 ⇒ ⇒ **每台机器可各自调**）
try:
    DEADLINE_SECONDS = float(sys.argv[3]) if len(sys.argv) > 3 else 45.0
except (IndexError, ValueError):
    DEADLINE_SECONDS = 45.0


def strip_device_prefix(path):
    """LM Link 的另一台设备：path 形如 "<deviceId>:<publisher>/<model>"。

    ⚠⚠⚠ **设备前缀必须剥掉再解析路径**（§5.65 实测的**第二个真 bug**）——
    旧实现把带前缀的整串当相对路径去 `os.path.join(downloadsFolder, p)`
    ⇒ **拼出来的路径必然不存在** ⇒ **凡是 LM Link 条目都被判成「实物不在」**
    ⇒ 而实测它们剥掉前缀后**指向的目录就在本机库里**（`incoai/Qwen3.6-35B-A3B-Splash` 等）
    ⇒ ⇒ **旧读数在系统性地低估「本机有实物」**。

    ⇒ 返回 `(device_id, 库内相对路径)`；没有前缀时 device_id 为空。
    """
    if not path:
        return "", ""
    head = path.split("/", 1)[0]
    if ":" in head:
        device, _, rest = path.partition(":")
        return device, rest
    return "", path


def _looks_like_model(path):
    """这个目录像不像一个模型目录（而不是随便一个文件夹）。"""
    try:
        names = os.listdir(path)
    except OSError:
        return False
    for name in names:
        if name == "config.json":
            return True
        if name.endswith(".safetensors") or name.endswith(".gguf"):
            return True
    return False


def _dir_bytes(path):
    """目录的递归字节和（只 stat，不读文件内容）。

    ⚠ `os.walk` 默认 **不跟随 symlink** ⇒ 不会顺着软链跑飞或成环。
    """
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def scan_library(root, max_depth, deadline=None):
    """**只读盘点**：模型库里的每一个模型目录 ＋ 它的递归字节和。

    ⚠⚠ **只报事实，不做匹配** —— 「哪个目录是哪个模型」由探针侧的
    **确定性 token 规则**去对（§5.65）；这里只负责把「**盘上到底有什么**」摆出来。
    ⇒ 这就是推广规则第一百二十八版的落点：
    **判「实物在不像」必须落到文件系统**，不能停在索引。
    ⚠ 深度有界（默认 3 层）⇒ 不会顺着软链或深目录跑飞。

    ⚠⚠⚥⚠▣ **§5.114：盘点必须自带【截止时间】** ——
      ⚠ **实测（2026-10-27 · MBP · `/Volumes/Model`）**：
      ⚠ `os.listdir` **6 秒后抛 `InterruptedError`** ⇒ ⇒ ⚠ **每个目录 6 秒**
      ⇒ ⇒ ⚠ **45 个模型目录 ≈ 240 秒** ⇒ ⇒ ⚠ **整个探针被拖死**
      ⇒ ⇒ ✅ **⇒ 到了截止时间就停 ⇒ ⇒ 报「不可判」（⚠ 不是「空盘点」）**
      ⚠⚠⚥ **空盘点 = 「库里什么都没有」** ⇒ ⇒ ⚠ **那是最贵的一种假绿**
    """
    out = []
    if not root or not os.path.isdir(root):
        return out, "OK"
    unreadable = []
    stack = [(root, 0)]
    while stack:
        # ⚠⚠⚥ **⚠ 截止时间就在【每一轮循环】的开头查** ——
        #   ⚠ **一次 `os.listdir` 就能吃掉 6 秒** ⇒ ⇒ ⚠ **查得晚 ⇒ 白跑一轮**
        if deadline is not None and time.time() > deadline:
            return out, "TIMEOUT"
        current, depth = stack.pop()
        try:
            entries = os.listdir(current)
        except OSError as exc:
            # ⚠⚠⚥⚠▣ **⚠⚠⚠ 这里原本是 `continue`（静默吞掉）** ——
            #   ⚠ **实测（MBP）：`os.listdir` 抛 `InterruptedError [Errno 4]`**
            #   ⇒ ⇒ ⚠ **旧行为：盘点返回 `[]` ⇒ 「模型库里有 0 个目录」**
            #   ⇒ ⇒ ⚠ **那是假绿** ⇒ ⇒ ✅ **⇒ 列不出来必须被记下来**
            unreadable.append({"dir": current, "error": type(exc).__name__})
            continue
        for name in entries:
            if name.startswith("."):
                continue
            full = os.path.join(current, name)
            if not os.path.isdir(full):
                continue
            if _looks_like_model(full):
                out.append({"path": os.path.relpath(full, root),
                            "bytes": _dir_bytes(full)})
            elif depth + 1 < max_depth and not os.path.islink(full):
                stack.append((full, depth + 1))
    # ⚠⚠⚥⚠▣ **根目录列不出来 ⇒ 整份盘点【不可判】**（⚠ **不是「空清单」**）
    if unreadable and not out:
        return out, "UNREADABLE"
    # ⚠⚠⚥⚠▣ **有子目录列不出来 ⇒ 盘点是【下限】**（⚠ 必须说清覆盖了多少）
    if unreadable:
        return out, "PARTIAL"
    return out, "OK"


def _run_scan(dl):
    """跑盘点 ⇒ **(inventory, state)**。

    ⚠⚠⚥⚠▣ **state 的取值就是这一层的诚实度**：
      · `OK`        ⇒ 整份盘点读到了
      · `PARTIAL`   ⇒ 有子目录列不出来 ⇒ **盘点是【下限】**
      · `UNREADABLE`⇒ **根目录列不出来** ⇒ **整份盘点不可判**（⚠ 不是空清单）
      · `TIMEOUT`   ⇒ 到了截止时间 ⇒ **不可判**
    """
    deadline = time.time() + DEADLINE_SECONDS
    try:
        inventory, state = scan_library(dl, SCAN_DEPTH, deadline)
    except Exception as exc:
        return None, "ERROR:%s" % type(exc).__name__
    if state in ("TIMEOUT", "UNREADABLE") or state.startswith("ERROR"):
        return None, state
    return inventory, state


if MODE == "scan":
    # ⚠⚠⚥⚠▣ **盘点单独一次调用**（⚠ 本地侧给它自己的超时 ⇒ ⇒ **超时可判**）
    _dl = sys.argv[2] if len(sys.argv) > 2 else ""
    _inv, _state = _run_scan(_dl)
    if _state == "OK":
        print(json.dumps({"state": "READ", "fs_inventory": _inv,
                          "fs_inventory_state": "READ"}, ensure_ascii=False))
    elif _state == "PARTIAL":
        # ⚠⚠⚥⚠▣ **部分列不出来 ⇒ 盘点是【下限】**（⚠ **不是「完整的 0」**）
        print(json.dumps({"state": "READ", "fs_inventory": _inv,
                          "fs_inventory_state": "PARTIAL",
                          "fs_inventory_detail": "有子目录列不出来 ⇒ 盘点是下限"},
                         ensure_ascii=False))
    else:
        # ⚠⚠⚥⚠▣ **⚠ 不可判 ≠ 空清单**（⚠ **空清单 = 「库里什么都没有」= 最贵的假绿**）
        print(json.dumps({"state": "UNRESOLVABLE",
                          "detail": "盘点不可判（%s）⇒ **不是空清单**" % _state,
                          "fs_inventory": None,
                          "fs_inventory_state": "UNRESOLVABLE"},
                         ensure_ascii=False))
    raise SystemExit(0)

try:
    with open(SETTINGS, encoding="utf-8") as fh:
        dl = json.load(fh).get("downloadsFolder")
except Exception as exc:
    print(json.dumps({"state": "ERROR",
                      "error": "读 settings 失败: %s" % type(exc).__name__}))
    sys.exit(0)
if not dl:
    print(json.dumps({"state": "ERROR",
                      "error": "settings 里没有 downloadsFolder"}))
    sys.exit(0)

try:
    proc = subprocess.run([LMS, "ls", "--json"], capture_output=True,
                          text=True, timeout=150)
except Exception as exc:
    print(json.dumps({"state": "ERROR",
                      "error": "跑 lms 失败: %s" % type(exc).__name__}))
    sys.exit(0)
if proc.returncode != 0:
    print(json.dumps({"state": "ERROR",
                      "error": (proc.stderr or "lms ls 失败")[:160]}))
    sys.exit(0)
try:
    models = json.loads(proc.stdout)
except ValueError:
    print(json.dumps({"state": "ERROR", "error": "lms ls --json 解析失败"}))
    sys.exit(0)
if not isinstance(models, list):
    print(json.dumps({"state": "ERROR",
                      "error": "lms ls --json 不是数组"}))
    sys.exit(0)

out = {}
for m in models:
    if not isinstance(m, dict):
        continue
    key = m.get("modelKey")
    if not key:
        continue
    p = m.get("path") or ""
    device, rel = strip_device_prefix(p)
    if rel.startswith("/"):
        full = rel
    elif rel:
        full = os.path.join(dl, rel)
    else:
        full = ""
    # ⚠⚠⚥⚠▣ **⚠ `os.path.exists` 在【任何】OSError 上都返回 False** ——
    #   ⚠ **「读不到」被说成「不在」** ⇒ ⇒ ⚠ **那会让整桶判成「索引失效」**
    #   ⇒ ⇒ ✅ **⇒ 改用 `os.stat` ＋ 分开报错** ⇒ ⇒ **不可判的那条单独计数**
    exists = None
    exists_state = "UNREADABLE"
    if not full:
        exists = False
        exists_state = "MISSING"
    else:
        try:
            os.stat(full)
            exists = True
            exists_state = "READ"
        except FileNotFoundError:
            exists = False
            exists_state = "MISSING"
        except OSError as exc:
            exists = None
            exists_state = "UNREADABLE:%s" % type(exc).__name__
    out.setdefault(key, []).append({
        "path": p, "rel_path": rel, "device": device, "exists": exists,
        "exists_state": exists_state,
        "remote_only": bool(device), "size_bytes": m.get("sizeBytes"),
        "type": m.get("type"),
    })
if MODE == "meta":
    # ⚠⚠⚥⚠▣ **⚠ meta 模式【不许带盘点】** ——
    #   ⚠ **实测（MBP）**：`lms ls` **0.1 秒**，盘点 **每个目录 6 秒**
    #   ⇒ ⇒ ⚠ **带盘点 ⇒ 元数据也被拖慢** ⇒ ⇒ ⚠ **两者一起丢**
    print(json.dumps({"state": "READ", "downloads_folder": dl, "models": out},
                     ensure_ascii=False))
    raise SystemExit(0)

# ⚠⚠⚥⚠▣ **盘点也要有截止时间**（⚠ `both` 模式下同样生效）
_inventory, _scan_state = _run_scan(dl)
if _scan_state == "OK":
    print(json.dumps({"state": "READ", "downloads_folder": dl,
                      "models": out,
                      "fs_inventory": _inventory,
                      "fs_inventory_state": "READ"},
                     ensure_ascii=False))
elif _scan_state == "PARTIAL":
    print(json.dumps({"state": "READ", "downloads_folder": dl,
                      "models": out,
                      "fs_inventory": _inventory,
                      "fs_inventory_state": "PARTIAL",
                      "fs_inventory_detail": "有子目录列不出来 ⇒ 盘点是下限"},
                     ensure_ascii=False))
else:
    # ⚠⚠⚥ **⚠ 不可判 ≠ 空盘点**（⚠ **空盘点 = 「库里什么都没有」= 最贵的假绿**）
    print(json.dumps({"state": "READ", "downloads_folder": dl,
                      "models": out,
                      "fs_inventory": None,
                      "fs_inventory_state": "UNRESOLVABLE",
                      "fs_inventory_detail": "盘点不可判（%s）" % _scan_state},
                     ensure_ascii=False))
'''


def read_model_ownership(ssh_alias=None, timeout=240, scan_timeout=45):
    """**模型归属层**（§5.50）：每个落点引用的模型，**实物在哪台机器、文件在不在**。

    ⚠⚠⚠ **必须跑在对机上** —— §5.41 实测：**本机的 `lms` 会跨机命中 MBP 的 LM Studio**
    ⇒ 在本机跑 `lms ls` 拿到的是**别的机器的模型清单**，却会被当成「本机」⇒ **必须拒**。
    ⇒ ⇒ **没有对机 ⇒ 不可判**（不是「没有模型」）。

    ⚠ **数据源是 `lms ls --json`**（不是 `/api/v1/models`）——
    后者是 LM Studio 的**索引**，**混着**「已下载」「索引残留」「另一台设备的 LM Link 引用」；
    前者才是**已下载清单**，且带 `path`（相对 `downloadsFolder`）⇒ **能落地核对文件在不在**。

    ⚠⚠⚠ **§5.65 订正：索引路径**不能**当判据** ——
    ① **设备前缀必须剥掉**再解析（否则 LM Link 条目**必然**判「不存在」）；
    ② **索引路径解析不到 ≠ 机器上没有**（§5.64 实测：12 条里有 4 条索引指不到，
    其中 3 条实物在**别的目录**下）⇒ ⇒ **必须同时做一次只读的文件系统盘点**
    ⇒ **判据落到文件系统**（推广规则第一百二十八版）。

    ⚠⚠⚥⚠▣ **§5.114：元数据与盘点【必须分成两次调用】** ——
      ⚠ **实测（2026-10-27 · MBP · `/Volumes/Model`）**：
      ⚠ `lms ls --json` ⇒ **0.1 秒 / 45 个模型**；⚠ `os.listdir` ⇒ **每个目录 6 秒**
      ⇒ ⇒ ⚠ **盘点 240 秒，元数据 0.1 秒** ⇒ ⇒ ⚠ **绑在一起 ⇒ 两者一起丢**
      ⇒ ⇒ ✅ **⇒ `meta` 一次（有界）＋ `scan` 一次（有界）**
      ⇒ ⇒ ✅ **⇒ 盘点超时 ⇒ 只有盘点不可判（⚠ 元数据与桶照旧）**
    """
    script = (MODEL_STORE_SCRIPT
              .replace('__LMS__', repr(LMS_BIN))
              .replace('__SETTINGS__', repr(LMS_SETTINGS))
              .replace('__DEPTH__', repr(LMS_SCAN_DEPTH)))
    if not ssh_alias:
        return {'state': 'UNDECIDED',
                'detail': '**没有对机就不判** —— 本机的 `lms` 会跨机命中别的机器'
                          '（§5.41），拿到的清单不是本机的'}
    base = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
            ssh_alias, pick_remote_python(ssh_alias), '-']
    # ① 元数据（⚠ **实测 0.1 秒** ⇒ ⇒ **不该和盘点绑在一起**）
    meta = _br.run_bounded(base + ['meta'], timeout=timeout, input=script)
    if meta['status'] != _br.STATUS_OK:
        return {'state': 'ERROR',
                'error': ('超时（%ds）' % timeout
                          if meta['status'] == _br.STATUS_TIMEOUT
                          else (meta['stderr'] or meta['status'])[:160])}
    out = (meta['stdout'] or '').strip()
    if not out:
        return {'state': 'ERROR',
                'error': (meta['stderr'] or '').strip()[:160] or '无输出'}
    try:
        payload = json.loads(out.splitlines()[-1])
    except ValueError:
        return {'state': 'ERROR', 'error': '解析失败'}
    if not isinstance(payload, dict) or payload.get('state') != 'READ':
        return payload if isinstance(payload, dict) else {
            'state': 'ERROR', 'error': '不是对象'}
    # ② 盘点（⚠ **单独有界** ⇒ ⇒ **超时只让盘点不可判**）
    dl = payload.get('downloads_folder') or ''
    scan = _br.run_bounded(base + ['scan', dl, str(int(scan_timeout))],
                           timeout=scan_timeout + 20, input=script)
    inventory = None
    scan_state = 'UNRESOLVABLE'
    scan_detail = ''
    if scan['status'] == _br.STATUS_OK and (scan['stdout'] or '').strip():
        try:
            sp = json.loads(scan['stdout'].strip().splitlines()[-1])
        except ValueError:
            sp = {}
        if isinstance(sp, dict) and sp.get('state') == 'READ':
            inventory = sp.get('fs_inventory')
            scan_state = (sp.get('fs_inventory_state')
                          or ('READ' if inventory is not None else 'UNRESOLVABLE'))
            scan_detail = sp.get('fs_inventory_detail') or ''
        else:
            scan_detail = (sp or {}).get('detail') or '盘点不可判'
    else:
        scan_detail = ('盘点超时（%ds）' % scan_timeout
                       if scan['status'] == _br.STATUS_TIMEOUT
                       else (scan['stderr'] or scan['status'])[:120])
    payload['fs_inventory'] = inventory
    payload['fs_inventory_state'] = scan_state
    payload['fs_inventory_detail'] = scan_detail
    return payload


def _is_loopback_url(url):
    """端点是不是**本机**（loopback）—— 归属判断的前提。

    ⚠⚠⚠ **这是「前缀口径」**（`http://localhost` 也算本机）⇒ **与 omlxc 的
    `is_loopback_url`（要求主机名能解析成 IP ⇒ `localhost` **不算**回环）不同口径**
    ⇒ ⇒ **本函数的调用方只有端口归属层**（`:797`）；
    ⚠ **控制通道与落点归属层必须用 `_is_loopback_host`**（omlcx 同款）
    ⇒ ⇒ **同名不同义是最容易静默漂移的一种**（§5.72 实测：同名函数被后定义遮蔽）。
    """
    s = str(url or '').strip()
    for prefix in ('http://127.', 'https://127.', 'http://localhost',
                   'https://localhost', 'http://[::1]', 'http://0.0.0.0'):
        if s.startswith(prefix):
            return True
    return False


def _ownership_tokens(text):
    """归一化 token：按**非字母数字**切分，**只留长度 ≥ 2 的**。

    ⚠ **为什么丢掉长度 1 的**：单个数字/字母（`4`/`8`/`a`）在模型名里到处都是
    ⇒ 留着会让「候选」匹配到一堆无关目录。
    ⚠ **为什么不做数字边界拆分**：`qwopus3.8` 拆成 `qwopus3` + `8` 之后
    `qwopus3` 已经不是原样 ⇒ 反而对不上 ⇒ **只按分隔符切**。
    ⚠ **长度 ≥2 的 token 集合** ⇒ 纯函数、无外部状态 ⇒ 可单测、可变异。
    """
    parts = re.split(r'[^a-z0-9]+', str(text or '').lower())
    return {p for p in parts if len(p) >= 2}


def match_fs_candidates(model_id, inventory):
    """在**只读盘点**里给这个模型找候选目录。

    ⇒ **纯 token 集包含**（模型的每个 token 都得出现在目录名里）——
    **不猜、不加权、不用体积**。
    ⚠⚠⚠ **为什么不用体积**：§5.65 实测，路由表声明的 `size_gb` 与实物字节数
    **最大差 92%**（`baai-bge-reranker-v2-m3-mlx` 声明 **1.2 GB**、实物 **2.3 GB**）
    ⇒ **体积不是可靠判据** ⇒ 只把它当**证据**报出来，不参与判定。
    ⚠ **返回的是「候选」不是「实物」** —— 多个落点可能指向同一个目录
    ⇒ **绝不据此判「实物在」**。
    """
    want = _ownership_tokens(str(model_id or '').split('/')[-1])
    if not want:
        return []
    hits = []
    for item in (inventory or []):
        name = str(item.get('path') or '').split('/')[-1]
        if want <= _ownership_tokens(name):
            hits.append(item)
    return hits


def audit_model_ownership(route, ownership):
    """**逐条落点：这个模型实物在哪、文件在不在**（§5.50 · §5.65 订正）。

    ⇒ **四个桶**（处置方向各不相同，混报就是错的）：

    | 桶 | 含义 | 该怎么办 |
    |---|---|---|
    | `LOCAL_PRESENT` | **实物在这台机器上**（路径解析得到、文件真的在），只是没加载 | ✅ **能救**（加载通道 / 加载动作） |
    | `REMOTE_ONLY` | **本机取不到**（登记来自别的设备，且剥掉设备前缀后路径仍不存在） | ⚠ **路由挂本机就是错的** ⇒ 要改指向或删落点 |
    | `INDEX_STALE` | **索引里有、但它指的那个位置没有文件**（索引指旧了 / 指错仓库名） | ⚠ **不能断定「机器上没有」** ⇒ 要看 `fs_candidates` |
    | `NOT_INDEXED` | **索引里压根没有这一条** | ⚠ **同样不能断定「机器上没有」** ⇒ 要看 `fs_candidates` |

    ⚠⚠⚠ **§5.65 的语义纠正（这是本节最重要的一处）**：
    旧版把 `PHANTOM` / `ABSENT` 当成「**实物不在**」用，
    ⇒ 而 §5.64 实测**证伪了它**（12 条里 **11 条实物在盘上**，
    只是**索引指不到**）⇒ ⇒ **旧桶名在说谎** ⇒
    **桶现在只描述「索引层面是什么」，不再声称「实物层面没有」**。
    ⇒ 「实物在不在」改由 **`fs_candidates`**（文件系统盘点里的候选）来回答，
    而它是**候选级别**的下界，**不是判定**。

    ⚠ **只报告、不拦** ⇒ **不改任何退出码**。
    ⚠ **读不到归属 ⇒ 不可判**（不是「没有」）。
    """
    out = {
        'state': 'UNDECIDED', 'detail': '没读到模型归属 ⇒ 不可判',
        'by_bucket': {}, 'total': 0, 'examples': [],
        'downloads_folder': None,
        # ⚠⚠ **文件系统盘点**（§5.65）—— 判据落到文件系统的落点
        # ⚠⚠⚥⚠▣ **§5.114：这几个数在「盘点读不到」时是【未知】**
        #   ⚠ **0 会被读成「盘上一个候选都没有」** ⇒ ⇒ ⚠ **那是最贵的假绿**
        'fs_inventory_count': None,
        'candidate_matched': None,
        'candidate_ambiguous': None,
        'candidate_shared_paths': None,
        'fs_inventory_state': 'UNRESOLVABLE',
    }
    if not ownership or ownership.get('state') != 'READ':
        out['detail'] = ('模型归属读不到 ⇒ **不可判**（不是「没有模型」）'
                         if ownership else '没做归属对账 ⇒ 不可判')
        if ownership and ownership.get('state') == 'ERROR':
            out['state'] = 'ERROR'
            out['detail'] = '模型归属读数失败：%s' % ownership.get('error')
        return out
    models = ownership.get('models') or {}
    # ⚠⚠⚥⚠▣ **§5.114：盘点不可判 ⇒ 这一层不可判**（⚠ **不是「0 个候选」**）
    inventory = ownership.get('fs_inventory')
    fs_readable = inventory is not None
    out['downloads_folder'] = ownership.get('downloads_folder')
    out['fs_inventory_count'] = len(inventory) if fs_readable else None
    out['fs_inventory_state'] = (ownership.get('fs_inventory_state')
                                  or ('READ' if fs_readable else 'UNRESOLVABLE'))
    # ⚠⚠⚥⚠▣ **覆盖不全 ⇒ 那个数是【下限】** ⇒ ⇒ **必须说清**
    out['fs_inventory_is_lower_bound'] = (out['fs_inventory_state'] == 'PARTIAL')
    # ⚠⚠⚠ **只判「用 LM Studio 的模型库」的后端**（§5.50）——
    #   `omlx_app` 的模型在**它自己的软链目录**里、`ollama` 在 **Ollama 的 pull 清单**里
    #   ⇒ 用 LM Studio 的清单去判它们 ⇒ **必然判 ABSENT** ⇒ **那是新的假红**。
    # ⇒ ⇒ 别的 kind 一律 **不可判**（明确说不可判，不假装判过）。
    kinds = {}
    bases = {}
    for b in (route.get('backend_list') or []):
        if isinstance(b, dict) and b.get('id'):
            kinds[b['id']] = str(b.get('kind') or '').strip().lower()
            bases[b['id']] = str(b.get('base_url') or '')
    buckets = {}
    examples = []
    skipped_other_kind = 0
    skipped_remote_backend = 0
    candidate_matched = 0
    candidate_ambiguous = 0
    fs_unresolved = 0
    exists_unresolved = 0
    candidate_paths = {}
    for pl in (route.get('placements_detail') or []):
        mid = pl.get('backend_model_id')
        bid = pl.get('backend_id')
        if not mid:
            continue
        if kinds.get(bid) not in LM_STUDIO_KINDS:
            skipped_other_kind += 1
            continue
        # ⚠⚠⚠ **只判「peer 本机」的后端**（§5.50）——
        #   **归属的主体是「哪个设备拥有这个文件」** ⇒ 远端后端（y7000p / macmini）
        #   的模型**本来就不在这台机器上** ⇒ 用本机的清单判它们 ⇒ **必然是假红**
        #   ⇒ 而我们**问不到那台机器的 `lms ls`** ⇒ **明确不可判**。
        if not _is_loopback_url(bases.get(bid)):
            skipped_remote_backend += 1
            continue
        entries = models.get(mid) or []
        # ⚠⚠⚥⚠▣ **索引路径的存在性【不可判】⇒ 这一条落点【不可判】** ——
        #   ⚠ **不许进任何桶**（⚠ 进桶 = 声称「实物不在」⇒ ⇒ **假绿**）
        #   ⚠ **也不许算进 `total`**（⚠ `total` = 「判过的条数」）
        if any(e.get('exists') is None for e in entries):
            exists_unresolved += 1
            continue
        out['total'] += 1
        if not entries:
            bucket = 'NOT_INDEXED'
        elif any(e.get('exists') for e in entries):
            bucket = 'LOCAL_PRESENT'
        elif any(e.get('remote_only') for e in entries):
            bucket = 'REMOTE_ONLY'
        else:
            bucket = 'INDEX_STALE'
        buckets[bucket] = buckets.get(bucket, 0) + 1
        # ⚠⚠⚠ **索引判不到时，去文件系统找候选**（§5.65）——
        #   这才是「实物在不在」的落点 ⇒ **不能停在索引**（推广规则第一百二十八版）。
        candidates = []
        if bucket in ('INDEX_STALE', 'NOT_INDEXED'):
            if fs_readable:
                candidates = match_fs_candidates(mid, inventory)
                if candidates:
                    candidate_matched += 1
                if len(candidates) > 1:
                    candidate_ambiguous += 1
                for cand in candidates:
                    candidate_paths.setdefault(cand.get('path'), []).append(mid)
            else:
                # ⚠⚠⚥⚠▣ **盘点读不到 ⇒ 这一格【不可判】**（⚠ 不是「0 个候选」）
                fs_unresolved += 1
        if bucket != 'LOCAL_PRESENT' and len(examples) < 12:
            examples.append({
                'placement_id': pl.get('placement_id'),
                'backend_model_id': mid,
                'backend_id': bid,
                'base_url': pl.get('base_url'),
                'bucket': bucket,
                'paths': [e.get('path') for e in entries][:3],
                # ⚠ **候选是「有嫌疑」，不是「实物在」** ⇒ 必须与桶名分开记
                'fs_candidates': [
                    {'path': c.get('path'), 'bytes': c.get('bytes')}
                    for c in candidates][:4],
            })
    out['state'] = 'READ'
    out['by_bucket'] = buckets
    out['examples'] = examples
    out['skipped_other_kind'] = skipped_other_kind
    out['skipped_remote_backend'] = skipped_remote_backend
    # ⚠⚠⚥⚠▣ **盘点不可判 ⇒ 这几个数是【未知】**（⚠ **不许折成 0**）
    out['candidate_matched'] = candidate_matched if fs_readable else None
    out['candidate_ambiguous'] = candidate_ambiguous if fs_readable else None
    out['fs_candidates_unresolved'] = fs_unresolved
    out['exists_unresolved'] = exists_unresolved
    # ⚠⚠⚠ **多个落点指向同一个候选目录** —— 这是**新的一层**：
    #   它意味着路由表**声明了同一个实物两次**（§5.64 实测：`google/gemma-4-e2b`
    #   与 `gemma-4-e2b-it-mlx-8bit` 指向同一个 5.9 GB 目录）⇒ 必须报出来。
    shared = {p: mids for p, mids in candidate_paths.items() if len(mids) > 1}
    out['candidate_shared_paths'] = len(shared) if fs_readable else None
    out['candidate_shared_detail'] = ([
        {'path': p, 'models': sorted(set(mids))} for p, mids in sorted(shared.items())]
        if fs_readable else None)
    out['detail'] = ('%d 条落点（**本机** LM Studio 系后端）的模型归属：%s'
                     % (out['total'],
                        ' · '.join('%s %d' % (k, v)
                                   for k, v in sorted(buckets.items()))
                        or '没有可判的落点'))
    if candidate_matched:
        out['detail'] += ('（**另有 %d 条在文件系统上找到了候选目录** ⇒ '
                          '**索引指不到 ≠ 机器上没有**）' % candidate_matched)
    if not fs_readable:
        out['detail'] += ('（⚠ **文件系统盘点不可判**（%s）⇒ ⇒ '
                          '**候选匹配不可判** —— ⚠ 不是「盘上一个候选都没有」）'
                          % (ownership.get('fs_inventory_detail') or '读不到'))
    elif out.get('fs_inventory_state') == 'PARTIAL':
        out['detail'] += ('（⚠ **盘点只覆盖了一部分** ⇒ ⇒ **目录数是【下限】**）')
    if exists_unresolved:
        out['detail'] += ('（⚠ **另有 %d 条落点的索引路径【存在性不可判】** ⇒ '
                          '**它们不进任何桶** —— ⚠ 不是「实物不在」）'
                          % exists_unresolved)
    if skipped_other_kind:
        out['detail'] += ('（另有 %d 条其它 kind 的落点**不可判**'
                          '—— 它们的模型不在这份清单里）' % skipped_other_kind)
    if skipped_remote_backend:
        out['detail'] += ('（另有 %d 条**远端**后端的落点**不可判**'
                          '—— 那台机器的清单我们问不到）' % skipped_remote_backend)
    return out


def read_route_table(path=OMLXC_CONFIG_REL, ssh_alias=None, timeout=120):
    """读**路由表**（omlxcd 的 `config.toml`）—— 只读，只发 JSON 出去。

    ⚠ 独立成脚本（而不是塞进采集脚本）—— 因为**解析逻辑必须能被单测覆盖**：
    塞在采集脚本里时，它既跑不到测试、变异也抓不住。
    """
    script = ROUTE_SCRIPT.replace('__PATH__', repr(path))
    if ssh_alias:
        cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
               ssh_alias, pick_remote_python(ssh_alias), '-']
    else:
        cmd = [pick_local_python(), '-']
    try:
        proc = _br.run_compat(cmd, input=script, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return {'state': 'ERROR', 'error': str(exc)[:120]}
    out = (proc.stdout or '').strip()
    if not out:
        return {'state': 'ERROR',
                'error': (proc.stderr or '').strip()[:160] or '无输出'}
    try:
        return json.loads(out.splitlines()[-1])
    except ValueError as exc:
        return {'state': 'ERROR', 'error': '解析失败: %s' % exc}


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def _read(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


def _fingerprint(value):
    import hashlib
    s = '' if value is None else str(value)
    return {'fingerprint_sha256_%d' % FINGERPRINT_LEN:
            hashlib.sha256(s.encode()).hexdigest()[:FINGERPRINT_LEN],
            'length': len(s), 'empty': s == ''}


# ── 本仓自己声明的端口（CI 上也有 ⇒ 门禁不空转） ───────────────────

def load_port_registry(root, ports_rel=PORTS_CONFIG):
    """读本仓 `config/ports.json` 里**与网关相关的端口声明**。

    这是**本仓的登记处** —— 「声明写在哪儿就对着哪儿核」。
    """
    text = _read(os.path.join(root, ports_rel))
    if text is None:
        return {'error': '读不到 %s' % ports_rel, 'ports': [], 'source': ports_rel}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'error': '解析 %s 失败: %s' % (ports_rel, exc), 'ports': [],
                'source': ports_rel}
    out = []
    every = []
    for p in data.get('ports') or []:
        if not isinstance(p, dict):
            continue
        # ⚠ §5.41：**别再丢字段** —— 原来只留 port/note/host，
        #   把 `asset_id`（这台端口归谁）与 `bind`（绑在哪）都扔了 ⇒
        #   探针**结构上无法回答「这个端点跑在哪台机器上」**。
        row = {'port': p.get('port'), 'note': (p.get('note') or '')[:80],
               'host': p.get('host'),
               'asset_id': p.get('asset_id'), 'bind': p.get('bind'),
               'service': p.get('service'), 'domain': p.get('domain'),
               # ⚠⚠⚥ **2026-11-09 补** —— `status` 以前被丢掉 ⇒ ⇒
               #   「这台机器上**这个服务**是不是**真在跑**」**结构上答不了**
               #   ⇒ ⇒ 「同一服务多机各一份」只能数**声明**、数不出**在跑**
               #   ⇒ ⇒ 计划中的端点（例：单位那台的 omlx:8000 = inactive）
               #      会被算成「多一份在跑」⇒ ⇒ **读到 ≠ 生效**。
               'status': p.get('status'),
               'forward_to': p.get('forward_to')}
        every.append(row)
        note = (p.get('note') or '') + ' ' + (p.get('service') or '') \
            + ' ' + (p.get('name') or '')
        if any(k in note for k in ('aetherforge', '网关', 'LLM', 'omlx', 'ollama')):
            out.append(row)
    return {'error': None, 'ports': out, 'all_ports': every,
            'source': ports_rel, 'total_ports': len(every)}


# ── 路由名字与请求成功率（§5.42）────────────────────────────────────

OMLXC_STATE_REL = '~/.config/omlxc/state.db'

#: **LM Studio 的 CLI 与设置**（§5.50）——
#: ⚠ **`lms` 跑在「跑 omlxc 的那台」** ⇒ 探针**必须在对机上跑它**
#: （§5.41 实测：本机的 `lms` 会跨机命中 MBP 的 LM Studio ⇒ 在本机跑会拿到别的机器的清单）。
#: ⚠ **`settings.json` 里的 `downloadsFolder` 才是模型库根**
#: （MBP 实测：`/Volumes/Model/LMStudio`）⇒ 清单里的 `path` 是**相对它**的 ⇒ 能落地核对。
LMS_BIN = '~/.local/bin/lms'
LMS_SETTINGS = '~/.lmstudio/settings.json'

#: ⚠⚠ **模型库盘点的深度上限**（§5.65）——
#: MBP 实测：模型目录在 `downloadsFolder/<publisher>/<model>` = **相对第 2 层**
#: ⇒ 默认 3 层足够，且**有界** ⇒ 不会顺着深目录或软链跑飞。
LMS_SCAN_DEPTH = 3

#: **哪些后端 kind 的模型库是 LM Studio 的**（§5.50）——
#: ⇒ **只有这些 kind 的落点**才用 `lms ls --json` 的清单去判「实物在不在」；
#: ⇒ 别的 kind（`omlx_app` 走自己的软链目录 · `ollama` 走 pull 清单）**不可判**
#: ⇒ **用错清单去判就是新的假红**（实测：omlx-app 的 8 条落点会被误判成「压根没有」）。
LM_STUDIO_KINDS = ('lm_studio', 'lm_link')

#: **哪些桶在 `policies` 之下、而 `policies` 整块没有运行时消费方**（§5.49）——
#:
#: §5.45 用 omlc 全仓 grep 查实：`presets` / `fallbacks` / `ollama_fallbacks` /
#: `resident_models` / `sampling_defaults` / `legacy_extensions` **只出现在 schema、
#: migration、测试、文档里**；生产代码里**只有 `daemon/composition.py:1459` 读
#: `policies.idle_ttl_seconds`**。
#:
#: ⇒ **引用这些桶里的名字缺失 ⇒ 是「死配置里的悬空引用」**
#: ⇒ **它不导致任何请求被拒**（名字从来不会被解析）⇒ **它是假红**。
#: ⚠ **假红不进 `config_drift`（门禁面）** —— 「要不要不再为死配置判红」属于 `#40`
#: ⇒ **会改 `--fail-on-config-drift` 的退出码行为 ⇒ 要你点头**。
#: ⚠⚠⚥ **2026-11-13 决议：⚠ 用户已点头** ⇒ ⇒ **死配置里的悬空引用不再判红**
#: ⇒ ⇒ **但仍照实报**（⚠ 落在 `dead_config_drift`）⇒ ⇒ **不是「没这回事」**。
DEAD_CONFIG_BUCKETS = ('fallbacks_keys', 'fallbacks_values', 'presets_values',
                       'resident_models')


def audit_route_names(route):
    """**声明引用的名字，在不在路由表里**（§5.42）。

    路由表的 `presets` / `fallbacks` / `resident_models` 都是**按名字**指向模型的。

    ⚠⚠ **「名字缺失」与「请求被拒」是两件事**（§5.49 订正）——
    本函数此前在 docstring 里断言「引用的名字不在 `models` 里 ⇒ 请求在候选阶段就被拒
    ⇒ 这是矛盾，不是缺口」。**那句话是错的**：
    上面这几个桶**全部位于 `policies` 之下**，而 §5.45 已用 omlc 全仓 grep 查实
    **`policies` 整块在 omlxc 里没有运行时消费方**（只有 `daemon/composition.py:1459`
    读 `policies.idle_ttl_seconds`）
    ⇒ ⇒ **这些名字**从来不会被解析** ⇒ **它们不导致任何请求被拒**
    ⇒ ⇒ **它们是「死配置里的悬空引用」** ⇒ **改它们不影响任何运行时行为**
    ⇒ ⇒ **它们是假红**（真红会淹没真问题，推广规则第七十五版）。

    ⚠ **但结论仍要照实报**：名字确实缺失 ⇒ 声明与实物不一致 ⇒ 仍是 `DRIFT`；
    ⚠ **本函数不删它们、也不改 verdict** —— ⚠ 只在组装 `config_drift` 时分流；
    ⚠ **⚠⚥ 这里的「DRIFT」说的是【声明与实物不一致】这个事实** —— 而**门禁面只看真红**
    ⚠ （⚠ `#40` 决议 · 2026-11-13 用户点头 ⇒ **死配置里的假红不进 `config_drift`**）
    ⚠ ⇒ ⇒ **但仍落在 `dead_config_drift` 里照实报**（⚠ 不是「没这回事」）。

    ⚠ **读不到路由表 ⇒ 不可判**（不是「没有缺陷」）。
    """
    if not route or route.get('state') != 'READ':
        return {'verdict': 'UNDECIDED', 'detail': '路由表读不到 ⇒ 名字对账**不可判**',
                'drift': [], 'referenced': [], 'missing': [],
                'model_ids': [], 'policy_refs': {},
                'dead_config_missing': 0, 'live_missing': 0}
    model_ids = route.get('model_ids') or []
    known = set(model_ids)
    refs = route.get('policy_refs') or {}
    # ⚠ **只查确实是「模型名」的桶** —— `presets_keys_not_models` 是**档位名**，
    #   `ollama_fallbacks_other_namespace` 属于 **ollama 名字空间** ⇒ 两者都不查
    #   （查了就是**假红**）。
    CHECKED = ('fallbacks_keys', 'fallbacks_values', 'presets_values',
               'resident_models')
    referenced = []
    missing = []
    for bucket in CHECKED:
        for name in refs.get(bucket) or []:
            referenced.append('%s:%s' % (bucket, name))
            if name not in known:
                missing.append({'bucket': bucket, 'name': name})
    drift = []
    for m in missing:
        drift.append({'kind': 'route_name_missing', 'host': route.get('host'),
                      'bucket': m['bucket'], 'name': m['name'],
                      # ⚠⚠ **这一条是不是「死配置里的悬空引用」**（§5.49）——
                      #   `CHECKED` 的四个桶**全部在 `policies` 之下**，
                      #   而 §5.45 查实 `policies` 无运行时消费方 ⇒ **它不导致请求被拒**
                      #   ⇒ **它是假红**（⚠ 2026-11-13 `#40` 决议 ⇒ **它不进
                      #   `config_drift`**，⚠ 但仍落在 `dead_config_drift` 里照实报）。
                      'dead_config': m['bucket'] in DEAD_CONFIG_BUCKETS,
                      'detail': '路由表的 %s 引用了 **%s**，但 models 里没有这个名字'
                                % (m['bucket'], m['name'])})
    dead = sum(1 for d in drift if d.get('dead_config'))
    live = len(drift) - dead
    detail = ('%d 条模型名引用里有 **%d 条指向不存在的模型**'
              % (len(referenced), len(missing))) if referenced \
        else '路由表里没有任何按名字的模型引用'
    if dead:
        detail += ('（**其中 %d 条是 `policies` 死配置里的悬空引用**'
                   ' ⇒ §5.45 实测该块**无运行时消费方** ⇒ **不影响任何运行时行为**'
                   '；**真红 %d 条**）' % (dead, live))
    return {'verdict': 'DRIFT' if drift else 'OK',
            'detail': detail,
            'drift': drift, 'referenced': referenced, 'missing': missing,
            'model_ids': model_ids, 'policy_refs': refs,
            'dead_config_missing': dead, 'live_missing': live,
            'skipped_buckets': sorted(set(refs) - set(CHECKED))}


REQUEST_SCRIPT = r"""
import json, os, sqlite3, sys
DB = os.path.expanduser(__PATH__)
if not os.path.exists(DB):
    print(json.dumps({"state": "ABSENT", "path": DB}))
    sys.exit(0)
try:
    con = sqlite3.connect("file:%s?mode=ro" % DB, uri=True)
    con.row_factory = sqlite3.Row
except Exception as exc:
    print(json.dumps({"state": "READ_ERROR", "error": type(exc).__name__}))
    sys.exit(0)
def q(sql):
    try:
        return [dict(r) for r in con.execute(sql)]
    except Exception:
        return []
def qx(sql, params=()):
    # 严格版取数：失败**不许**静默变成空集。
    # ⚠⚠⚠ **为什么要有严格版**（§5.76）：
    #   `q()` 把任何异常吞成 [] ⇒ 一次「列还没加」的查询失败
    #   ⇒ **归因读数变成 0 条** ⇒ ⇒ **静默零**（§5.52：静默零比红更危险）。
    # ⇒ ⇒ 这里把错误**带回来**，让上层报「不可判」，而不是报「0」。
    try:
        return [dict(r) for r in con.execute(sql, params)], None
    except Exception as exc:
        return [], type(exc).__name__
total = q("SELECT COUNT(*) n, SUM(success) ok FROM request_metrics")
day = q("SELECT substr(observed_at,1,10) d, COUNT(*) n, SUM(success) ok "
        "FROM request_metrics WHERE substr(observed_at,1,10) >= date('now','-1 day') "
        "GROUP BY d ORDER BY d")
daily = q("SELECT substr(observed_at,1,10) d, COUNT(*) n, SUM(success) ok "
          "FROM request_metrics WHERE substr(observed_at,1,10) >= date('now','-7 day') "
          "GROUP BY d ORDER BY d")
reasons = q("SELECT error_code, COUNT(*) n FROM request_metrics "
            "WHERE success=0 AND substr(observed_at,1,10) >= date('now','-1 day') "
            "GROUP BY error_code ORDER BY n DESC LIMIT 10")
last_ok = q("SELECT observed_at FROM request_metrics WHERE success=1 "
            "ORDER BY rowid DESC LIMIT 1")
# ── §5.75：**归因能力**（请求账里有没有「要的是哪个模型」这一列）────────
# ⚠⚠⚠ **为什么这是「能力位」而不是一个普通读数**：
#   实测（MBP，2026-10-24）：`request_metrics` **没有** `requested_model` 这一列
#   ⇒ ⇒ **失败根本不可归因** —— 分不清「业务失败」与「仪表自检流量」
#   ⇒ ⇒ 而这两者在数字上**长得一模一样**（都是 `no_candidate`）。
#   ⇒ ⇒ 所以「能不能归因」必须**自己可机检** ⇒ 上游加列之后，这一格会自己变绿。
_cols = {}
for _t in ('request_metrics', 'route_audits'):
    _names = [r.get('name') for r in q("PRAGMA table_info(%s)" % _t)]
    _cols[_t] = sorted(n for n in _names if n)
attribution = {
    'request_metrics_has_requested_model': 'requested_model' in (_cols.get('request_metrics') or []),
    'route_audits_has_requested_model': 'requested_model' in (_cols.get('route_audits') or []),
    'columns': _cols,
}
# ── 真滚动 24 小时窗（§5.46）────────────────────────────────────
# ⚠ **为什么不用 SQL 直接比**：`observed_at` 形如 `2026-10-23T13:10:10.197135+00:00`
#   （**带微秒、带时区偏移**）⇒ 纯字符串比较会在**时区偏移不同**时错序。
#   ⇒ 这里用**日历粗筛（≥7 天，含边界）** 拉小体积，再在 **Python 侧按真实时刻切 24 小时**。
# ⚠⚠⚠ **§5.76：这列可能还不存在**（上游没加列的机器上）⇒ **不能直接 select**
#   ⇒ 直接 select 会抛错 ⇒ 旧库上**整窗读数变成 0** ⇒ ⇒ **静默零**（§5.52）。
#   ⇒ ⇒ **先量列在不在**，在才 select。
_has_rm = 'requested_model' in (_cols.get('request_metrics') or [])
_recent_cols = "request_id, observed_at, success, error_code" + (", requested_model" if _has_rm else "")
recent = q("SELECT %s FROM request_metrics "
           "WHERE substr(observed_at,1,10) >= date('now','-7 day')" % _recent_cols)
import datetime
# ⚠⚠⚠ **让 ISO 时间解析与解释器版本无关**（§5.52）——
# Python 3.11 之前 `datetime.fromisoformat` **只认 3 位或 6 位的小数秒**
# ⇒ 同一个探针在 3.9 与 3.11+ 上会给出**不同的窗口读数**。
# ⚠⚠ **这段代码跑在对机上** ⇒ **必须自带这一份**（不能依赖宿主机的模块）。
import re as _re
_RE_FRAC = _re.compile(r'\.(\d+)')


def _normalize_iso(text):
    m = _RE_FRAC.search(text)
    if not m:
        return text
    return text[:m.start()] + '.' + (m.group(1) + '000000')[:6] + text[m.end():]


_cut = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=24)
_cut6 = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=6)
roll_total = 0
roll_ok = 0
roll_reasons = {}
r6_total = 0
r6_ok = 0
# ⚠⚠⚠ **逐小时直方图**（§5.75）——
#   **为什么要逐小时而不是只给两个窗**：
#   实测（MBP，2026-10-24）：24h 滚动窗里 **295 次失败中有 273 次来自一段
#   连续 8 小时的事故**（10-23 05:00–13:00 UTC）⇒ ⇒ **「41% 的成功率」是
#   **被那 8 小时污染的数字**，**不能**用来证明「恢复得怎么样」。
#   ⇒ ⇒ 只报「两个窗」= **只报一个被污染的数** ⇒ 必须把**形状**也报出来。
_hourly = {}
# ⚠⚠⚠ **§5.76：滚动 24h 窗内的每一次失败，都要留下「事实」** ——
#   后面要用它去 `route_audits` 里把这次失败的**归因**捞出来。
_failed_window = []
for _r in recent:
    _ts = _r.get('observed_at')
    if not _ts:
        continue
    try:
        _d = datetime.datetime.fromisoformat(_normalize_iso(_ts))
    except (ValueError, TypeError):
        # ⚠⚠ **不许写裸 `except Exception`** —— 那样连「名字写错」都会被
        # 吞成「这一行不算」⇒ **静默零**（§5.52：静默零比红更危险）。
        continue
    if _d.tzinfo is None:
        _d = _d.replace(tzinfo=datetime.timezone.utc)
    _d = _d.astimezone(datetime.timezone.utc)
    _e = _hourly.setdefault(_d.strftime('%Y-%m-%dT%H'), {'n': 0, 'ok': 0})
    _e['n'] += 1
    if _r.get('success'):
        _e['ok'] += 1
    if _d > _cut6:
        r6_total += 1
        if _r.get('success'):
            r6_ok += 1
    if _d <= _cut:
        continue
    roll_total += 1
    if _r.get('success'):
        roll_ok += 1
    else:
        _ec = _r.get('error_code') or '(none)'
        roll_reasons[_ec] = roll_reasons.get(_ec, 0) + 1
        _failed_window.append({
            'rid': _r.get('request_id'),
            'model': (_r.get('requested_model') if _has_rm else None),
            'error': _ec,
        })
roll = {"n": roll_total, "ok": roll_ok,
        "reasons": sorted(roll_reasons.items(), key=lambda kv: -kv[1])[:10],
        "cut": _cut.isoformat()}
hourly = [{'h': k, 'n': v['n'], 'ok': v['ok']} for k, v in sorted(_hourly.items())]
# ── §5.76：**失败归因**（失败的那一刻，要的模型到底有没有落点）──────
# ⚠⚠⚠ **为什么必须查 `route_audits`**：
#   `request_metrics` 只说「失败了」；`route_audits` 才记着**当次**每个落点
#   为什么被拒 ⇒ ⇒ 「要的模型一个落点都没有」是**可证的**，而且是
#   **时间局部**的（用当次 audit）⇒ ⇒ **不需要拿现在的路由表去套历史**
#   ⇒ ⇒ 路由表改了也不会让历史归因失真。
# ⚠ **只读**：只有 SELECT；分块查（SQLite 变量数有上限）。
_audit_read_error = None
_audit_rows = []
_failed_ids = [f['rid'] for f in _failed_window if f.get('rid')]
for _i in range(0, len(_failed_ids), 400):
    _chunk = _failed_ids[_i:_i + 400]
    _rows, _err = qx(
        "SELECT request_id, selected_placement_id, rejection_json FROM route_audits "
        "WHERE request_id IN (%s)" % ",".join("?" * len(_chunk)), _chunk)
    if _err and _audit_read_error is None:
        _audit_read_error = _err
    _audit_rows.extend(_rows)
_audit_map = {}
for _row in _audit_rows:
    _rid = _row.get('request_id')
    if _rid:
        _audit_map[_rid] = _row
# ⚠ **只带「判据需要的事实」**，不带整份 rejection_json（32 条落点 × 数百行
#   ⇒ 光是它就有几百 KB）⇒ ⇒ 传回宿主的只有：选中过没有、拒绝理由的**去重集合**。
_failure_facts = []
for _f in _failed_window:
    _a = _audit_map.get(_f.get('rid'))
    if _a is None:
        _failure_facts.append({'m': _f.get('model'), 'e': _f.get('error'),
                               'a': 'NO_AUDIT', 'sel': 0, 'rs': [],
                               'spid': None, 'pr': {}})
        continue
    try:
        _rej = json.loads(_a.get('rejection_json') or '{}')
    except ValueError:
        _rej = {}
    if not isinstance(_rej, dict):
        _rej = {}
    _failure_facts.append({
        'm': _f.get('model'), 'e': _f.get('error'), 'a': 'AUDIT',
        'sel': 1 if _a.get('selected_placement_id') else 0,
        'spid': _a.get('selected_placement_id') or None,
        'rs': sorted(set(str(v) for v in _rej.values())),
        # ⚠⚠⚠ **§5.77：带上「是哪个落点被拒、因为什么」** ——
        #   一次**后端级**的判死（版本上界 / 探活失败）会**同时打死那个后端上的
        #   全部落点** ⇒ 但账里**只看得到一条**（被请求的那个模型的落点）——
        #   其余落点**先被 `model_mismatch` 挡掉了** ⇒ **一个字都没留下**
        #   ⇒ ⇒ **爆炸半径在账上不可见**（§5.77 实测：12 条落点全灭，账上只有 1 条）。
        #   ⇒ ⇒ 所以必须把「非 `model_mismatch` 的拒绝」连同**落点名**带回来。
        #   ⚠ **只带非 `model_mismatch` 的**：那一条对**所有别的模型的落点**都成立
        #   ⇒ 全带回来就是 33 条 × 数百行 ⇒ 几百 KB（§5.76 已经踩过这个体积坑）。
        'pr': {str(k): str(v) for k, v in _rej.items()
               if str(v) != 'model_mismatch'},
    })
print(json.dumps({"state": "READ", "path": DB,
                  "total": (total or [{}])[0],
                  "day": day, "daily": daily,
                  "reasons": reasons,
                  "rolling_24h": roll,
                  "hourly": hourly,
                  "recent_6h": {"n": r6_total, "ok": r6_ok},
                  "attribution": attribution,
                  "failure_facts": _failure_facts,
                  "audit_read_error": _audit_read_error,
                  "last_success": (last_ok or [{}])[0].get("observed_at")},
                 ensure_ascii=False))
"""


def classify_route_failure(selected, reasons):
    """一次路由失败的归因（**纯函数** —— §5.76，便于单测钉住）。

    ⚠⚠⚠ **判据来自 planner 的判定顺序**（`scheduler/planner.py: evaluate`）：
      `model_id` 不匹配 → ``model_mismatch``；**匹配之后**才轮到
      ``authorization / stale / unavailable / capability / context / memory /
      capacity / local_security``。
    ⇒ ⇒ **「拒绝理由里有没有非 `model_mismatch` 的项」＝「要的模型当时有没有落点」**
    ⇒ ⇒ **选中过落点**也说明模型有落点（失败发生在选中之后）。
    ⇒ ⇒ 这条判据是**时间局部**的（用当次 audit），**不受现在的路由表变动影响**。

    :param selected: 当次是否**选中过**落点
    :param reasons: 当次各落点的拒绝理由（去重后的集合）
    :returns: ``'BUSINESS'``（模型有落点，失败在业务侧）·
      ``'CONFIG_HOLE'``（要的模型一个落点都没有 ⇒ 配置洞）·
      ``'UNCLASSIFIED'``（当次 audit 没有拒绝理由 ⇒ 不可判）
    """
    if selected:
        return 'BUSINESS'
    if not reasons:
        return 'UNCLASSIFIED'
    if all(reason == 'model_mismatch' for reason in reasons):
        return 'CONFIG_HOLE'
    return 'BUSINESS'


def summarize_request_metrics(data):
    """请求账 → 汇总读数（**纯函数** —— 便于单测钉住，§5.42）。

    ⚠⚠ **两个窗口，两个口径，别混用（§5.46 订正）**：
      · `window_*` ＝ **日历窗**（昨天零点起，≈ 37 小时）——
        SQL 用 `substr(observed_at,1,10) >= date('now','-1 day')` 判。
        ⚠ **不能用 `observed_at > datetime('now','-1 day')`**：前者是 `T` 分隔、
          后者是空格分隔 ⇒ **字符串比较会把全部历史都算进来**（§5.42 自己踩过一次，
          差点把「24 小时零成功」这个**假读数**写进台账）。
      · `rolling_24h_*` ＝ **真滚动 24 小时窗** —— 在远端用 Python 按**真实时刻**切
        （`observed_at` 带微秒与时区偏移 ⇒ 纯字符串比较会错序）。
    ⇒ ⚠ **引用成功率必须说清是哪个窗**：故障恢复后**滚动窗会先变差**
      （分母继续进失败、成功只从修复那一刻开始涨）⇒ **必须同时给短窗**（第六十九版）。
    """
    if not isinstance(data, dict) or data.get('state') != 'READ':
        return {'state': (data or {}).get('state', 'UNKNOWN'),
                'detail': (data or {}).get('detail', '读不到'),
                'window_total': None, 'window_success': None,
                'window_rate': None,
                'rolling_24h_total': None, 'rolling_24h_success': None,
                'rolling_24h_rate': None}
    day = data.get('day') or []
    total = data.get('total') or {}
    day_n = sum(int(r.get('n') or 0) for r in day)
    day_ok = sum(int(r.get('ok') or 0) for r in day)
    out = dict(data)
    out['window'] = 'calendar_from_yesterday_midnight'
    out['window_total'] = day_n
    out['window_success'] = day_ok
    out['window_rate'] = (day_ok / day_n) if day_n else None
    roll = data.get('rolling_24h') or {}
    r_n = roll.get('n')
    r_ok = roll.get('ok')
    out['rolling_24h_total'] = r_n
    out['rolling_24h_success'] = r_ok
    out['rolling_24h_rate'] = ((r_ok / r_n) if (r_n and r_ok is not None)
                               else None)
    out['rolling_24h_reasons'] = roll.get('reasons')
    out['rolling_24h_cut'] = roll.get('cut')
    out['lifetime_total'] = total.get('n')
    out['lifetime_success'] = total.get('ok')
    # ── §5.75：窗口形状 + 归因能力 ───────────────────────────────────
    hourly = data.get('hourly') or []
    out['hourly'] = hourly
    segments, contaminated = judge_incident_segments(hourly)
    out['incident_segments'] = segments
    out['window_contaminated'] = contaminated
    recent6 = data.get('recent_6h') or {}
    r6_n = recent6.get('n')
    r6_ok = recent6.get('ok')
    out['recent_6h_total'] = r6_n
    out['recent_6h_success'] = r6_ok
    out['recent_6h_rate'] = ((r6_ok / r6_n) if (r6_n and r6_ok is not None) else None)
    attribution = data.get('attribution') or {}
    out['attribution'] = attribution
    out['attributable'] = bool(attribution.get('route_audits_has_requested_model')
                                or attribution.get('request_metrics_has_requested_model'))
    # ⚠⚠⚠ **诚实边界**（§5.75）：**分母里混着「仪表自检流量」** ——
    #   仪器（`aictl check` 之类）**按设计**会去试那些「不在任何后端清单里」的目标
    #   ⇒ ⇒ 那些请求**必然** `no_candidate` ⇒ ⇒ **它们不是业务失败**。
    #   ⚠ **服务器侧没有 `requested_model` 这一列 ⇒ 自检与业务分不开**
    #   ⇒ ⇒ **本层只报「形状」，绝不报「业务成功率」**。
    detail_bits = []
    if contaminated:
        _in = [s for s in segments if s.get('in_window')]
        detail_bits.append(
            '⚠ **窗口被污染**：近 24h 内有 **%d 段连续事故**（逐小时失败率 ≥ 50%%）'
            '⇒ ⇒ **这个成功率不能用来证明「恢复得怎么样」**'
            % (len(_in) if _in else len(segments)))
    # ── §5.76：失败归因（**分类不依赖新列** —— 判据在 `route_audits` 里）────
    # ⚠⚠⚠ **关键设计**：分类（业务失败 vs 配置洞）**不需要** `requested_model`
    #   ⇒ ⇒ **上游加列之前就能算**；新列的作用是**说出是哪个模型**，
    #   好让「排除配置洞」这个判断**可被审计**。
    facts = data.get('failure_facts') or []
    kinds = {'BUSINESS': 0, 'CONFIG_HOLE': 0, 'UNCLASSIFIED': 0, 'NO_AUDIT': 0}
    by_model = {}
    unattributed = 0
    for fact in facts:
        if fact.get('a') == 'NO_AUDIT':
            kind = 'NO_AUDIT'
        else:
            kind = classify_route_failure(fact.get('sel'), fact.get('rs') or [])
        kinds[kind] = kinds.get(kind, 0) + 1
        model = fact.get('m')
        if not model:
            unattributed += 1
            continue
        rec = by_model.setdefault(model, {'failed': 0, 'BUSINESS': 0, 'CONFIG_HOLE': 0,
                                           'UNCLASSIFIED': 0, 'NO_AUDIT': 0, 'errors': {}})
        rec['failed'] += 1
        rec[kind] = rec.get(kind, 0) + 1
        code = fact.get('e') or '(none)'
        rec['errors'][code] = rec['errors'].get(code, 0) + 1
    out['failure_kinds'] = kinds
    out['failure_by_model'] = by_model
    out['unattributed_failures'] = unattributed
    out['models_without_placement'] = sorted(
        model for model, rec in by_model.items() if rec.get('CONFIG_HOLE'))
    # ⚠⚠ **业务成功率**＝把「配置洞」排除掉（那是**配置问题**，不是舰队失败）。
    #   ⇒ 排除项**必须可审计** ⇒ 有失败说不出是哪个模型时 ⇒ 这个数只是**上界**。
    business_failures = kinds.get('BUSINESS', 0)
    # ⚠⚠⚠ **§5.77 订正：「可审计」的分母是「分不出来的失败」，不是「点不出名字的失败」** ——
    #   分类判据（`BUSINESS` vs `CONFIG_HOLE`）**只需要当次 audit 的拒绝理由集合**，
    #   **不需要 `requested_model`**（§5.75/§5.76 的设计本来就是这么定的：
    #   「分类不依赖新列 · 新列只负责点名」）。
    #   ⇒ ⇒ **「点不出名字」只影响「点名」，不影响「分类」** ——
    #   ⇒ ⇒ 旧读法会把「排除项不可审计 ⇒ 只是上界」这个结论**永久地**挂在探针上，
    #   即使排除集**可证为空**（§5.77 实测：全账 8284 次失败，配置洞 **0** ⇒
    #   排除集是空的 ⇒ ⇒ **那个率是实测值，不是上界**）。
    #   ⚠ **分不出来的那两类必须留在分母里** —— `UNCLASSIFIED` / `NO_AUDIT`
    #   既不是「业务失败」也不是「配置洞」⇒ **不许从分母里悄悄消失**（静默零那一族）。
    unclassifiable = kinds.get('UNCLASSIFIED', 0) + kinds.get('NO_AUDIT', 0)
    rate_total = (r_ok or 0) + business_failures + unclassifiable
    out['business_failures'] = business_failures
    out['unclassifiable_failures'] = unclassifiable
    out['business_rate_total'] = rate_total
    out['business_rate'] = ((r_ok / rate_total)
                            if (rate_total and r_ok is not None) else None)
    out['business_rate_auditable'] = (unclassifiable == 0)
    out['audit_read_error'] = data.get('audit_read_error')
    if not out['attributable']:
        detail_bits.append(
            '⚠ **失败不可归因**：请求账**没有**「要的是哪个模型」这一列 '
            '⇒ ⇒ **分不清「业务失败」与「仪表自检」** ⇒ **只报形状，不报业务成功率**')
    if unclassifiable:
        detail_bits.append(
            '⚠ **有 %d 次失败分不出是不是业务失败**（audit 行缺失，或当次没有拒绝理由）'
            '⇒ ⇒ 「业务成功率」只能当**上界**看（排除项不可审计）' % unclassifiable)
    if unattributed:
        detail_bits.append(
            '⚠ **有 %d 次失败说不出是哪个模型**（老数据或未接线）⇒ ⇒ **点不出名字**；'
            '⚠ **这不影响「业务失败 / 配置洞」的分类** —— 那条判据不需要名字'
            '（§5.77 订正）' % unattributed)
    if detail_bits:
        out['detail'] = '；'.join(detail_bits)
    return out


def attribute_failures_to_backends(facts, placement_backends=None,
                                   backend_state=None, endpoint_states=None):
    """把失败归到**后端**上（§5.77，**纯函数** —— 便于单测钉住）。

    ⚠⚠⚠ **为什么必须有这一层（§5.77 实测，MBP）**：
      一次「**整个后端被判死**」的事件（**版本上界** / 探活失败 / 外置卷卡死）
      会**同时打死那个后端上的全部落点**
      ⇒ 但请求账里**只看得到一条** —— 被请求的那个模型的落点；
      其余落点**先被 `model_mismatch` 挡掉了** ⇒ **一个字都没留下**
      ⇒ ⇒ **爆炸半径在账上不可见**（实测：12 条落点全灭，账上只有 1 条）。
    ⇒ 这一层把「落点 → 后端」接上 ⇒ ⇒ **失败能归到后端**，
      并把「那个后端上有多少条落点不可路由」一并报出来（**爆炸半径**）。

    ⚠⚠⚠ **「声明 vs 执行」的对账**：
      一个后端**所有落点都不可路由**、而**它的端点其实活着**
      ⇒ ⇒ **不是模型不在，是整个后端被判死了**（**版本契约**那一类，§5.44）
      ⇒ ⇒ **这一格必须能机检**，否则下一次又是一次 29 小时的黑箱。

    :param facts: §5.76 的 `failure_facts`（每条带 `pr`：落点 → 拒绝理由）
    :param placement_backends: ``{placement_id: backend_id}``（§5.43 的模型清单）
    :param backend_state: ``{backend_id: {'placements', 'routable', 'dead_placements'}}``
    :param endpoint_states: ``{backend_id: endpoint_state}``（端点实测）
    :returns: ``{'failure_by_backend', 'backends_killing_failures', 'blast_radius',
      'dead_backends_with_live_endpoint', 'unmapped_failures',
      'no_placement_cause', 'verdict', 'detail'}``
    """
    out = {
        'failure_by_backend': {},
        'backends_killing_failures': [],
        'blast_radius': {},
        'dead_backends_with_live_endpoint': [],
        'unmapped_failures': 0,
        'no_placement_cause': 0,
        'verdict': 'OK',
        'detail': '',
    }
    pmap = placement_backends or {}
    bstate = backend_state or {}
    eps = endpoint_states or {}
    for fact in facts or []:
        cause = dict(fact.get('pr') or {})
        spid = fact.get('spid')
        if spid:
            cause.setdefault(str(spid), 'selected')
        if not cause:
            # ⚠ **没有落点级原因** = 配置洞（模型压根没落点）或 audit 行缺失
            #   ⇒ ⇒ **不是某个后端的锅** ⇒ 不进后端归因。
            out['no_placement_cause'] += 1
            continue
        hit_backends = set()
        for pid, reason in cause.items():
            bid = pmap.get(str(pid))
            if not bid:
                out['unmapped_failures'] += 1
                continue
            rec = out['failure_by_backend'].setdefault(
                bid, {'failed': 0, 'placements': [], 'reasons': {}})
            if str(pid) not in rec['placements']:
                rec['placements'].append(str(pid))
            key = str(reason)
            rec['reasons'][key] = rec['reasons'].get(key, 0) + 1
            hit_backends.add(bid)
        # ⚠⚠⚠ **一次失败只算一次** —— 一条失败**可能命中同一个后端上的多条落点**
        #   ⇒ ⇒ 失败计数必须按**后端去重**，否则「这个后端吃掉了多少次失败」会翻倍。
        #   ⚠ **只加已经在册的后端** —— 计数不许凭空造出一个不存在的条目。
        for bid in sorted(hit_backends):
            out['failure_by_backend'][bid]['failed'] += 1
    # ── 爆炸半径：吃了失败的那个后端，它自己有多少条落点不可路由 ──────────
    for bid, rec in out['failure_by_backend'].items():
        st = bstate.get(bid) or {}
        total = st.get('placements')
        dead = st.get('dead_placements')
        if dead is None and total is not None and st.get('routable') is not None:
            dead = total - st['routable']
        out['blast_radius'][bid] = {
            'failures': rec['failed'],
            'backend_placements': total,
            'backend_dead_placements': dead,
            'endpoint_state': eps.get(bid),
            'placements_seen': sorted(rec['placements']),
        }
        if (total and dead is not None and dead >= total
                and eps.get(bid) == 'READ'):
            # ⚠⚠⚠ **整个后端全灭、端点却活着** ⇒ **声明说不可用、实物说可用**
            out['dead_backends_with_live_endpoint'].append(bid)
    out['backends_killing_failures'] = sorted(
        out['failure_by_backend'],
        key=lambda b: (-out['failure_by_backend'][b]['failed'], b))
    out['dead_backends_with_live_endpoint'] = sorted(
        out['dead_backends_with_live_endpoint'])
    if not out['failure_by_backend']:
        out['verdict'] = 'OK'
        out['detail'] = '没有可归到后端的失败'
    elif out['dead_backends_with_live_endpoint']:
        out['verdict'] = 'DEGRADED'
        out['detail'] = (
            '⚠⚠⚠ **%d 个后端「所有落点都不可路由、端点却活着」**（%s）'
            '⇒ ⇒ **不是模型不在，是整个后端被判死了**（版本契约那一类，§5.44）'
            % (len(out['dead_backends_with_live_endpoint']),
               '、'.join(out['dead_backends_with_live_endpoint'])))
    else:
        out['verdict'] = 'DEGRADED'
        out['detail'] = (
            '失败归到 %d 个后端：%s'
            % (len(out['failure_by_backend']),
               '、'.join('%s(%d 次)' % (b, out['failure_by_backend'][b]['failed'])
                         for b in out['backends_killing_failures'][:5])))
    return out


def judge_incident_segments(hourly, *, min_n=3, fail_rate=0.5):
    """逐小时直方图 → **连续事故段**（§5.75，**纯函数**）。

    ⚠⚠⚠ **为什么要有这一段**：实测（MBP，2026-10-24）——
      24h 滚动窗里 **295 次失败中有 273 次来自一段连续 8 小时的事故**
      ⇒ ⇒ **「41% 的成功率」是被那段事故污染的数字**
      ⇒ ⇒ 只报两个窗 = **只报一个被污染的数**。

    :param hourly: ``[{'h': '2026-10-23T05', 'n': 33, 'ok': 0}, ...]``（UTC 小时）
    :param min_n: 一个小时至少要有这么多请求才参与判定（**样本太少不算事故**）
    :param fail_rate: 失败率 ≥ 这个数算「坏小时」
    :returns: ``(segments, contaminated)`` —— 段是 ``{'from', 'to', 'n', 'ok'}``
    """
    rows = []
    for r in (hourly or []):
        try:
            n = int(r.get('n') or 0)
            ok = int(r.get('ok') or 0)
        except (TypeError, ValueError):
            continue
        h = r.get('h')
        if not h or n <= 0:
            continue
        rows.append((str(h), n, ok))
    rows.sort()
    segments = []
    cur = None
    for h, n, ok in rows:
        bad = (n >= min_n) and ((n - ok) / float(n) >= fail_rate)
        if bad:
            if cur is None:
                cur = {'from': h, 'to': h, 'n': 0, 'ok': 0}
            cur['to'] = h
            cur['n'] += n
            cur['ok'] += ok
        elif cur is not None:
            segments.append(cur)
            cur = None
    if cur is not None:
        segments.append(cur)
    # ⚠ **污染判定只看最近 24 小时**（与滚动窗同口径）——
    #   半小时前的事故**不该**污染「现在」的读数。
    # ⚠⚠⚠ **窗口必须按「钟点」算，不能按「桶数」算**（§5.75 实测踩到）：
    #   **没有请求的小时根本不在直方图里** ⇒ 若取「最后 24 个桶」，
    #   窗口会**往回多算好几个钟点** ⇒ ⇒ 实测把 30–39 小时前的事故
    #   **误判成「污染现在」** ⇒ ⇒ 那就是**恒红的假红**（推广规则：假红同样要清）。
    #   ⇒ ⇒ 这里用「最新桶往前 24 个**钟点**」来定窗口。
    recent_hours = set()
    if rows:
        import datetime as _dt
        try:
            latest = _dt.datetime.strptime(rows[-1][0], '%Y-%m-%dT%H').replace(
                tzinfo=_dt.timezone.utc)
            start = latest - _dt.timedelta(hours=23)
            for h, _n, _ok in rows:
                try:
                    hh = _dt.datetime.strptime(h, '%Y-%m-%dT%H').replace(
                        tzinfo=_dt.timezone.utc)
                except ValueError:
                    continue
                if hh >= start:
                    recent_hours.add(h)
        except ValueError:
            recent_hours = {h for h, _n, _ok in rows[-24:]}
    in_window = 0
    for seg in segments:
        seg_hours = {h for h, _n, _ok in rows
                     if seg['from'] <= h <= seg['to']}
        seg['in_window'] = bool(seg_hours & recent_hours)
        seg['hours'] = len(seg_hours)
        if seg['in_window']:
            in_window += 1
    return segments, in_window > 0


def read_request_metrics(ssh_alias=None, path=OMLXC_STATE_REL, timeout=60):
    """读 omlxc 的**请求账**（只读 SQLite）—— 端到端成功率这一层（§5.42）。

    ⚠ 这是**运行时目录**里的文件 ⇒ 读不到就是**不可判**，不是「0 次请求」。
    """
    if not ssh_alias:
        return {'state': 'UNDECIDED', 'detail': '没测对机 ⇒ 不可判'}
    script = REQUEST_SCRIPT.replace('__PATH__', repr(path))
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
           ssh_alias, 'python3 -']
    try:
        proc = _br.run_compat(cmd, input=script, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return {'state': 'READ_ERROR', 'error': str(exc)[:120]}
    out = (proc.stdout or '').strip().splitlines()
    if not out:
        return {'state': 'UNDECIDED', 'detail': '对机没有输出 ⇒ 不可判'}
    try:
        data = json.loads(out[-1])
    except ValueError:
        return {'state': 'READ_ERROR', 'error': '解析失败'}
    return summarize_request_metrics(data)


# ── 可路由模型数（§5.43）──────────────────────────────────────────
#
# ⚠ **为什么不能只看路由表**：路由表声明 28 个模型，但那是**声明**。
#   omlxcd 自己的模型清单（`GET /api/v1/models`）才带**运行态**：
#   `available` / `ready` / `loaded` / `authorized`。
#   ⇒ 实测（MBP）：**28 个里只有 8 个真能选出候选**，
#     其中 **MBP 本机只有 1 个**（LM Studio 上唯一加载着的 splash）。
#   ⚠ **加载着 ≠ 可路由** —— `mythos-fast` 就是 `loaded=True` 却
#     `available=False`（实物在、声明说不行）。
#
# ⚠ **只用 GET**：绝不调用 `/models/{id}/load`、绝不调用 `routes/plan`
#   （后者可能触发按需加载 ⇒ **有副作用**）。

OMLXC_SOCK_REL = '~/.config/omlxc/omlxcd.sock'
OMLXC_APP_STATUS_URL = 'http://127.0.0.1:8000/api/status'
OMLXC_ADAPTER_GLOB = '~/.local/share/uv/tools/omlxc/lib/*/site-packages/omlxc/adapters/omlx_app.py'
# ⚠⚠⚠ **§5.78：App 的设置文件** —— **只取白名单字段**（`model.model_dir`），
#   **绝不打印** `auth.api_key` / `secret_key` 那一块（§5.69 的密钥纪律）。
OMLX_APP_SETTINGS_REL = '~/.omlx/settings.json'

# ══════════════════════════════════════════════════════════════════════
# §5.80 第 13 面「部署漂移」—— **已装运行时 vs 上游**
# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚠⚠⚠ **为什么判据是「逐特征」而不是「拿单个文件 diff 定位整版」**（§5.80 ① 的实测教训）：
#   PR 103/104/105/106/107 **每一版都改过 `composition.py`**
#   ⇒ ⇒ 拿这一个文件去比，命中哪个 commit 取决于「**最后改它的是谁**」
#   ⇒ ⇒ **拿只能量一个零件的尺子去量整车** ⇒ ⇒ **本波第一版就是这么做的 ⇒ 两个数全错**。
#   ⇒ ⇒ ✅ **正确判据 =「逐个 PR 的特征在已装包里在不在」**（下面这张表就是）。
#
# ⚠ **每条特征 = 「一个文件 + 一个必须出现的字面量」**：
#   · `file` 为空 ⇒ **文件必须存在**（PR 106 新增文件的那种）
#   · `needle` 为空 ⇒ **文件存在即算在位**（不再查内容）
#   · 两个都空 ⇒ **非法**（一条什么都不查的特征 = 永远「在位」的假绿）
#
# ⚠⚠⚠ **特征清单必须跟着上游走** —— **上游合了新 PR，这里就得加一行**
#   ⇒ ⇒ **否则这一面会给出假绿**（「清单没更新」和「已装包没更新」长得一模一样）。
#   ⇒ ⇒ **⚠ 这正是本面自己的「部署漂移」** ⇒ ⇒ **所以清单本身也要有「期望值」**。
DEPLOY_FEATURES = (
    # (特征名, 相对已装包根的路径, 必须出现的字面量, 说明)
    ('PR104_failure_attribution',
     'dataplane/telemetry.py', 'requested_model',
     '失败请求要能说出「它要的是哪个模型」（§5.76）'),
    ('PR105_credential_ref',
     'adapters/omlx_app.py', 'credential_ref',
     'oMLX App 探测请求要带凭据引用'),
    ('PR106_local_reranker',
     'daemon/local_reranker.py', '',
     '本地 MLX reranker 接进守护进程（新增文件）'),
    ('PR107_physical_memory_budget',
     'daemon/composition.py', '_local_physical_memory_gb',
     'loopback 后端用本机物理内存当预算，不再用声明值（#47 面 1）'),
    ('PR107_kv_cache_in_budget',
     'daemon/composition.py', 'estimate_kv_cache_mb',
     'KV cache 进内存预算（#47 面 3）'),
)

# ⚠ **已装包根**（相对路径）—— 两台机同构（uv tool 的布局一样）
INSTALLED_PACKAGE_ROOT = '~/.local/share/uv/tools/omlxc/lib/python3.13/site-packages/omlxc'


def summarize_deploy_drift(data, features=DEPLOY_FEATURES):
    """**已装运行时 vs 期望的特征集** → 判定（§5.80 第 13 面，**纯函数**）。

    ⚠⚠⚠⚠⚠ **这一面存在的理由**（§5.80 实测）：
      「上游合了 PR」与「本机跑的是那一版」之间，隔着一条**没有任何守卫**的链：
      `上游合并 → 源码检出 → 装包 → 重启 → 库迁移`
      ⇒ ⇒ **这五步没有一步会被任何调度核对**
      ⇒ ⇒ **实测**：两台机的 `omlxc` 都报 `v3.4.0`（**版本号相同 ≠ 代码相同**），
      而 **mini 已是最新、MBP 缺 3 个 PR** ⇒ ⇒ **「版本号」不是判据，「特征」才是**。

    ⚠⚠⚠ **这一面的两条铁律**（都是本波踩出来的）：
      ① **不许拿「历史存量」判「能力是否生效」** ——
         ⚠ **本波第一版把「历史失败行 `requested_model` 全空」读成了「PR 104 没生效」**
         ⇒ ⇒ **真相：那些失败全在部署之前，部署之后一条失败都没有**
         ⇒ ⇒ **「修复之后没再发生」会把存量读数伪装成「功能没生效」**
         ⇒ ⇒ **这一面只看【当前已装文件里的特征】**，不看任何历史数据；
      ② **一条什么都不查的特征 = 永远「在位」的假绿** ⇒ ⇒ **「文件不存在 + 字面量为空」判非法**。

    ⚠ **读不到 ⇒ 不可判**（不是「没漂移」也不是「漂移了」）。

    :param data: 远端脚本的输出（``{'state': 'READ', 'features': {...}}``）
    :param features: 期望的特征集（**默认本仓声明的那份** ⇒ CI hermetic）
    :returns: ``{'state', 'verdict', 'present', 'missing', 'unreadable', 'detail'}``
    """
    if not isinstance(data, dict) or data.get('state') != 'READ':
        # ⚠⚠⚠⚠⚠ **「已装包根不存在」（NO_INSTALL）⇒ 不可判** ——
        #   ⚠ **CI runner 上压根没装 omlxc** ⇒ ⇒ **那不是「这一版没部署」**
        #   ⇒ ⇒ **报「全缺」＝ 恒红的假红** ⇒ ⇒ **必须分开**（§5.60）
        _st = (data or {}).get('state', 'UNKNOWN')
        _why = ('⚠ **这台机上没有已装的 omlxc 包**（CI runner 常态）'
                if _st == 'NO_INSTALL'
                else (data or {}).get('detail', '读不到'))
        return {'state': _st,
                'detail': _why + ' ⇒ ⇒ **部署漂移不可判**'
                if _st == 'NO_INSTALL' else _why,
                'verdict': 'UNDECIDED', 'present': [], 'missing': [],
                'unreadable': [], 'expected': []}
    raw = data.get('features') or {}
    if not isinstance(raw, dict):
        raw = {}
    present, missing, unreadable = [], [], []
    for item in features:
        # ⚠⚠⚠ **先判长度再取下标** —— ⚠ 否则一条残缺的清单会让整层 `IndexError` 崩掉
        #   ⇒ ⇒ **崩掉 ⇒ 这一层的读数全丢** ⇒ ⇒ **比「判成不可判」糟得多**
        if not isinstance(item, (tuple, list)) or len(item) < 3:
            # ⚠⚠⚠ **尽量报出【名字】**（而不是整个元组）——
            #   ⇒ ⇒ **操作员要能一眼看出是哪条清单坏了**（`"('PR_bad',)"` 看不出来）
            unreadable.append(str(item[0]) if (isinstance(item, (tuple, list))
                                               and item) else str(item))
            continue
        name = item[0]
        rel = item[1]
        needle = item[2]
        # ⚠⚠⚠ **「什么都不查」的特征 = 永远在位 = 假绿** ⇒ 判非法
        #   （裸文件名 + 空字面量 ⇒ 它查不出任何东西）
        if not rel or (not needle and rel.split('/')[-1] == rel):
            unreadable.append(name)
            continue
        rec = raw.get(name)
        if not isinstance(rec, dict):
            # ⚠ **远端没报这个特征** ⇒ **不可判**（不是「缺」）
            unreadable.append(name)
            continue
        if rec.get('state') == 'MISSING':
            missing.append(name)
            continue
        if rec.get('state') != 'READ':
            unreadable.append(name)
            continue
        if needle and not rec.get('found'):
            # ⚠ **文件在、字面量不在** ⇒ **这一版没部署**
            missing.append(name)
            continue
        present.append(name)
    out = dict(data)
    out['present'] = sorted(present)
    out['missing'] = sorted(missing)
    out['unreadable'] = sorted(unreadable)
    out['expected'] = sorted(
        (i[0] for i in features
         if isinstance(i, (tuple, list)) and len(i) >= 1),
        key=str)
    # ⚠⚠⚠⚠⚠ **§5.83：计数版**（声明机制比的是【数】，不是列表）
    #   ⚠ **「逐特征在位」这个判据是列表型的** ⇒ ⇒ **折成计数** ⇒ ⇒ **才可机检**
    #   ⇒ ⇒ 于是 §7 的「部署漂移」行可以写 〔机检 `deploy_drift.expected_count=5` …〕
    out['expected_count'] = len(out['expected'])
    out['present_count'] = len(out['present'])
    out['missing_count'] = len(out['missing'])
    out['unreadable_count'] = len(out['unreadable'])
    if unreadable and not (present or missing):
        out['verdict'] = 'UNDECIDED'
        out['detail'] = ('⚠ **一条特征都读不出来** ⇒ ⇒ **部署漂移不可判**'
                         '（读不到 ≠ 没漂移）')
        return out
    if missing:
        out['verdict'] = 'DEGRADED'
        out['detail'] = (
            '⚠⚠⚠ **已装运行时缺 %s 个特征**（%s）⇒ ⇒ **这一版没部署到这台机器**'
            ' ⇒ ⇒ **「上游合了」≠「本机生效了」**（§5.80）'
            % (len(missing), '、'.join(sorted(missing))))
        if unreadable:
            out['detail'] += '；⚠ **另有 %s 条不可判**（%s）' % (
                len(unreadable), '、'.join(sorted(unreadable)))
        return out
    out['verdict'] = 'OK'
    out['detail'] = ('✅ **已装运行时的 %s 条特征全部在位** ⇒ ⇒ **这一版已部署**'
                     % len(present))
    if unreadable:
        out['detail'] += '；⚠ **另有 %s 条不可判**（%s）' % (
            len(unreadable), '、'.join(sorted(unreadable)))
    return out


# ⚠⚠⚠⚠⚠⚠⚠⚠⚠ **第 14 面：本机读数 vs 方案声明**（§5.82）
#
# ⚠ **为什么要有这一面**（§5.82 的实测与推理）：
#   ① ⚠⚠⚠ **§7 度量表的「现在」列是纯手写的** ⇒ ⇒ **里面的数字一个都机检不到**
#      ⇒ ⇒ 而 `plan_coverage_probe` **刻意不查数字**，理由写在常量处：
#      「**CI runner 上那些读数必然不同** ⇒ 那是恒红，不是检查」（推广规则第三十四版）；
#   ② ⚠⚠⚠ **但那个理由只对【时变 / 机变】的数字成立** ——
#      **结构性数字**（同一个文件、同一台机 ⇒ 同一个数）**是可以重跑核对的**；
#   ③ ⚠⚠⚠⚠⚠ **而推广规则第二百零七版说「读数会因别人动手而腐 ⇒ 必有能重跑的机检」**
#      ⇒ ⇒ ⚠⚠⚠ **那台机上的机检必须【在那台机上】跑**（CI 上恰恰读不到那些会腐的数）
#      ⇒ ⇒ ⇒ **所以声明必须带【机器身份】**（§5.62 的 `machine_node`）；
#   ④ ⇒ ⇒ ✅ **于是：声明写成「指标路径 = 值 @ 机器」**，
#      ⇒ ⇒ **本机只比【同一台机】的声明** ⇒ **别台的声明 ⇒ 不可判（不判红）**；
#   ⑤ ⇒ ⇒ ⚠⚠ **而「两台机的声明不一致」这件事本身就是一个读数** ⇒ ⇒
#      **它就是「配置是机器相对的」的机检证据**（§5.80 ③-2 那个结论的可核对版本）。
#
# ⚠ **只报告、不拦**（§4.9）：这一面是**读数对账**，不是门禁；
# ⚠ **判红只发生在「同一台机上、声明与实测不一致」**。
#
# ⚠⚠⚠ **声明里能出现的指标路径是【白名单】** ——
#   ⚠ **不许让文档指定任意 JSON 路径**（那等于让文档指挥探针去读任意东西）
#   ⇒ ⇒ **只有下面这张表里的路径可被核对**
#   ⚠⚠⚠⚠⚠ **§5.84：白名单【各探针自持】** ——
#   ⚠ **这个探针只认【模型侧】的路径**；别的探针的路径归别的探针管
#   ⇒ ⇒ ✅ **声明的解析与比较由共享实现做**（`_declared_vs_measured.py`），
#   ⚠ **本文件只提供「本探针读得到哪些路径」这张表**
DECLARED_METRICS = {
    'route_table.models': ('route_table', 'models'),
    'route_table.placements': ('route_table', 'placements'),
    'route_table.backends': ('route_table', 'backends'),
    # ⚠⚠⚠⚠⚠ **§5.83：把 §7 的另两行也接上**（模型侧，同一个探针 ⇒ 不用跨探针取数）
    #   ⚠ **清单型判据没法写进 `路径=值`** ⇒ ⇒ **只能接【计数版】**
    #   ⇒ ⇒ 于是「部署漂移」与「权重可用性/取证痕迹」三行有了可重跑锚点
    'deploy_drift.expected_count': ('deploy_drift', 'expected_count'),
    'deploy_drift.present_count': ('deploy_drift', 'present_count'),
    'deploy_drift.missing_count': ('deploy_drift', 'missing_count'),
    'storage_dependency.models_count': ('storage_dependency', 'models_count'),
    'storage_dependency.models_on_external_volume_count': (
        'storage_dependency', 'models_on_external_volume_count'),
    'storage_dependency.volumes_dirty_count': (
        'storage_dependency', 'volumes_dirty_count'),
}
# ⚠⚠⚠⚠⚥⚠⚠ **§5.84：这套机制的实现已抽成【一份字节】** ——
#   ⚠ **原来它长在这个文件里** ⇒ ⇒ **只有模型侧这一个探针能用**
#   ⇒ ⇒ ⚠ **而 §7 有 7 行是别的探针的读数** ⇒ ⇒ **它们核不了**
#   ⇒ ⇒ ✅ **所以按推广规则第二百一十版抽成共享实现**
#   （`scripts/_declared_vs_measured.py`）—— **各探针各自调用、各持各的白名单**
#   ⇒ ⇒ ⚠ **本文件只剩【本探针读得到哪些路径】这张表 + 两个薄封装**
#   ⇒ ⇒ ⚠⚠⚠ **不许在这里再写一份实现** —— 那就是 §5.78 那个病（两份实现必然分叉）。
from _declared_vs_measured import (  # noqa: E402  —— §5.84 的唯一真源
    DECLARED_CLAIM_RE, DECLARED_ITEM_RE, DECLARATION_ZONES, PLAN_DOC_REL,
    plan_declaration_zone, parse_declared_claims, collect_readings,
    declared_vs_measured,
)
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.84：判定算法在共享实现里


def summarize_declared_vs_measured(decls, readings, node):
    """**本机读数 vs 方案声明** ⇒ 判定（§5.82 第 14 面）—— **薄封装**。

    ⚠⚠⚠ **判定算法在共享实现里**（`scripts/_declared_vs_measured.py`）——
    ⚠ **这里只做一件事：把【本探针的白名单】递给它**
    ⇒ ⇒ ⚠ **所以白名单是本探针自持的**（推广规则第二百一十九版）。
    """
    return _dvm.summarize_declared_vs_measured(
        decls, readings, node, DECLARED_METRICS)


def _declared_vs_measured(route, plan_path=None, node=None,
                           route_is_local=True, sections=None):
    """第 14 面的现场装配（§5.82）—— **只读** —— **薄封装**。

    ⚠⚠⚠ **两个前提，少一个都判不了**：
      ① **路由表必须是【本机】读的** —— ⚠ **fleet 模式下路由表是【对机】读的**
         ⇒ ⇒ **对机的声明该在对机上核**（在那台机上跑这个探针）
         ⇒ ⇒ **本机拿对机的路由表去比本机的声明 = 比错了对象**；
      ② **方案文档要读得到** —— ⚠ **读不到 ⇒ 不可判**（不是「一致」，§5.60）。
    """
    # ⚠⚠⚠⚠⚥⚠⚠ **§5.83：读数可以来自多个段**（`sections`）——
    #   ⚠ **同一个探针的多个段**（`route_table` / `deploy_drift` /
    #   `storage_dependency`）⇒ ⇒ **不用跨探针取数**
    #   （⚠ 跨探针就要引入「读别的探针的输出」那条管道了 ⇒ ⇒ **§5.84 的正解是共享实现**）
    sources = {'route_table': route}
    if isinstance(sections, dict):
        sources.update(sections)
    not_local = None
    if not route_is_local:
        not_local = ('⚠ **路由表是从【对机】读的** ⇒ ⇒ **那台机的声明该在'
                     '那台机上核**（在那台机上跑这个探针）'
                     '⇒ ⇒ **本机拿对机的读数比本机的声明 = 比错了对象**'
                     '⇒ ⇒ **不可判**（不是「一致」）')
    return _dvm.declared_vs_measured(
        sources, plan_path=plan_path, node=node, whitelist=DECLARED_METRICS,
        not_local_reason=not_local)


def summarize_version_compat(data):
    """**后端版本 vs 适配器兼容上界** → 判定（§5.44，**纯函数**）。

    ⚠ **为什么这一层必须存在**：omlxcd 的 `omlx_app` 适配器有一个**硬编码**的
    版本上界，且比较是**严格小于**：

        not (self._minimum_version <= version < self._maximum_version)

    ⇒ oMLX App 一旦升级越过上界，适配器就判 `compatible=False`
    ⇒ **该后端全部已加载 placement 一律 `available=False`**
    ⇒ 路由表里绝大多数模型选不出候选 ⇒ **每笔请求都落云端**
    ⇒ 而网关端到端仍 100% 成功 ⇒ **静默无告警**。

    ⚠ **同一个病已经复发过两次**（2026-08-26 的 0.6.2、2026-10-23 的 0.7.2）
    ⇒ 每一版 App 升级都要有人记得改上界 ⇒ **那就让它变成机检**。

    ⚠ **读不到 ⇒ 不可判**（不是「兼容」也不是「不兼容」）。
    """
    if not isinstance(data, dict) or data.get('state') != 'READ':
        return {'state': (data or {}).get('state', 'UNKNOWN'),
                'detail': (data or {}).get('detail', '读不到'),
                'app_version': None, 'min_version': None, 'max_version': None,
                'compatible': None, 'verdict': 'UNDECIDED'}
    app = data.get('app_version')
    lo = data.get('min_version')
    hi = data.get('max_version')
    out = dict(data)
    if app is None or lo is None or hi is None:
        out['compatible'] = None
        out['verdict'] = 'UNDECIDED'
        out['detail'] = '版本三元组读不全 ⇒ **不可判**（读不到 ≠ 兼容）'
        return out
    compatible = bool(lo <= app < hi)
    out['compatible'] = compatible
    out['verdict'] = 'OK' if compatible else 'OUT_OF_BOUNDS'
    if compatible:
        out['detail'] = ('oMLX App %s 在适配器兼容范围内 [%s, %s)'
                         % (fmt_version(app), fmt_version(lo), fmt_version(hi)))
    else:
        out['detail'] = ('⚠ oMLX App %s **超出适配器兼容上界 %s** ⇒ '
                         '适配器会判 incompatible ⇒ **该后端全部 placement '
                         '一律不可用**，而网关端到端仍 100%% 成功（云兜底）'
                         % (fmt_version(app), fmt_version(hi)))
    return out


def fmt_version(v):
    """版本三元组 → 字符串（读不出来就如实说读不出来）。"""
    try:
        return '.'.join(str(int(x)) for x in v)
    except (TypeError, ValueError):
        return str(v)


VERSION_SCRIPT = r"""
import glob, json, os, re, sys, urllib.request

STATUS_URL = sys.argv[1]
ADAPTER_GLOB = sys.argv[2]

out = {"state": "READ"}

# ① 应用版本（只读 GET）
try:
    with urllib.request.urlopen(STATUS_URL, timeout=15) as resp:
        doc = json.loads(resp.read().decode("utf-8", "replace"))
    out["app_version_raw"] = doc.get("version")
    ver = doc.get("version")
    if isinstance(ver, str):
        parts = ver.split(".")
        if len(parts) >= 2:
            nums = []
            for p in parts[:3]:
                m = re.match(r"^(\d+)", p)
                nums.append(int(m.group(1)) if m else 0)
            while len(nums) < 3:
                nums.append(0)
            out["app_version"] = tuple(nums)
except Exception as exc:
    print(json.dumps({"state": "READ_ERROR", "error": type(exc).__name__,
                      "detail": "读不到 %s" % STATUS_URL}))
    sys.exit(0)

# ② 适配器里的兼容上下界（只读文件）
paths = sorted(glob.glob(os.path.expanduser(ADAPTER_GLOB)))
if not paths:
    print(json.dumps({"state": "READ", "app_version": out.get("app_version"),
                      "detail": "找不到适配器文件 ⇒ **不可判**"}))
    sys.exit(0)
out["adapter_path"] = paths[0]
try:
    src = open(paths[0], encoding="utf-8").read()
except Exception as exc:
    print(json.dumps({"state": "READ_ERROR", "error": type(exc).__name__}))
    sys.exit(0)
for name, key in (("DEFAULT_MINIMUM_VERSION", "min_version"),
                  ("DEFAULT_MAXIMUM_VERSION", "max_version")):
    m = re.search(r"^%s\s*=\s*\(([^)]*)\)" % name, src, re.M)
    if m:
        nums = []
        for x in m.group(1).split(","):
            x = x.strip()
            if x.isdigit():
                nums.append(int(x))
        if len(nums) == 3:
            out[key] = tuple(nums)
print(json.dumps(out, ensure_ascii=False))
"""


def read_version_compat(ssh_alias=None, status_url=OMLXC_APP_STATUS_URL,
                         adapter_glob=OMLXC_ADAPTER_GLOB, timeout=90):
    """读 **oMLX App 版本** 与 **适配器兼容上界**（只读）—— §5.44。

    ⚠ 只读：一次 `GET /api/status` ＋ 读一个源码文件。
    ⚠ 读不到 ⇒ **不可判**，不判「兼容」也不判「不兼容」。
    """
    if not ssh_alias:
        return summarize_version_compat(
            {'state': 'UNDECIDED',
             'detail': '没测对机 ⇒ 版本兼容性**不可判**'})
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
           ssh_alias, pick_remote_python(ssh_alias), '-', status_url,
           adapter_glob]
    try:
        proc = _br.run_compat(cmd, input=VERSION_SCRIPT, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return summarize_version_compat(
            {'state': 'READ_ERROR', 'error': str(exc)[:120]})
    out = (proc.stdout or '').strip().splitlines()
    if not out:
        return summarize_version_compat(
            {'state': 'UNDECIDED', 'detail': '对机没有输出 ⇒ 不可判'})
    try:
        data = json.loads(out[-1])
    except ValueError:
        return summarize_version_compat(
            {'state': 'READ_ERROR', 'error': '解析失败'})
    return summarize_version_compat(data)


MODELS_SCRIPT = r"""
import http.client, json, os, socket, sys

class UnixHTTP(http.client.HTTPConnection):
    def __init__(self, path, timeout=30):
        http.client.HTTPConnection.__init__(self, "localhost", timeout=timeout)
        self._unix_path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self._unix_path)

sock_path = os.path.expanduser(sys.argv[1])
try:
    con = UnixHTTP(sock_path, timeout=30)
    con.request("GET", "/api/v1/models")
    resp = con.getresponse()
    raw = resp.read().decode("utf-8", "replace")
    data = json.loads(raw)
except Exception as exc:
    print(json.dumps({"state": "READ_ERROR", "error": type(exc).__name__}))
    sys.exit(0)
items = (data.get("data") or {}).get("items")
if not isinstance(items, list):
    print(json.dumps({"state": "READ_ERROR", "error": "NO_ITEMS"}))
    sys.exit(0)
rows = []
for it in items:
    pl = []
    for p in (it.get("placement_states") or []):
        pl.append({"placement_id": p.get("placement_id"),
                   "backend_id": p.get("backend_id"),
                   "available": bool(p.get("available")),
                   "ready": bool(p.get("ready")),
                   "authorized": bool(p.get("authorized"))})
    rows.append({"id": it.get("id"),
                 "available": bool(it.get("available")),
                 "ready": bool(it.get("ready")),
                 "loaded": bool(it.get("loaded")),
                 "authorized": bool(it.get("authorized")),
                 "fresh": bool(it.get("fresh")),
                 "placements": pl})
print(json.dumps({"state": "READ", "models": rows}, ensure_ascii=False))
"""


def summarize_model_availability(data):
    """模型清单 → **可路由模型数**（§5.43，**纯函数** —— 便于单测钉住）。

    ⚠ **可路由 ＝ `available` ∧ `ready`** —— **加载着不等于可路由**。
    ⚠ **「加载了却不可路由」单独计数** —— 那是**实物在、声明说不行**，
      与「声明有、实物没有」方向相反，是**另一种缝**。
    ⚠ **读不到 ⇒ 不可判**（不是「0 个可路由」）。
    """
    if not isinstance(data, dict) or data.get('state') != 'READ':
        return {'state': (data or {}).get('state', 'UNKNOWN'),
                'detail': (data or {}).get('detail', '读不到'),
                'total': None, 'routable': None,
                'loaded_but_unavailable': None, 'unauthorized': None,
                'per_backend': {}, 'routable_ids': [],
                'loaded_but_unavailable_ids': [],
                'verdict': 'UNDECIDED', 'models': []}
    models = data.get('models') or []
    total = len(models)
    routable = []
    loaded_but_unavailable = []
    unauthorized = []
    per_backend = {}
    # ⚠⚠⚠ **§5.77：落点 → 后端的映射必须留下来** ——
    #   请求账里记的是「哪个**落点**被拒」，而**判死是后端级的事**
    #   ⇒ ⇒ 没有这张表，**失败就归不到后端上** ⇒ ⇒ 「爆炸半径」看不见。
    placement_backends = {}
    for m in models:
        mid = m.get('id')
        if m.get('available') and m.get('ready'):
            routable.append(mid)
        elif m.get('loaded'):
            loaded_but_unavailable.append(mid)
        if not m.get('authorized'):
            unauthorized.append(mid)
        for p in m.get('placements') or []:
            bid = p.get('backend_id')
            pid = p.get('placement_id')
            if not bid:
                continue
            if pid:
                placement_backends[str(pid)] = str(bid)
            rec = per_backend.setdefault(
                bid, {'placements': 0, 'routable': 0,
                      'loaded_but_unavailable': 0, 'dead_placements': 0})
            rec['placements'] += 1
            if p.get('available') and p.get('ready'):
                rec['routable'] += 1
            else:
                rec['dead_placements'] += 1
            if not (p.get('available') and p.get('ready')) and m.get('loaded'):
                rec['loaded_but_unavailable'] += 1
    out = dict(data)
    out['total'] = total
    out['routable'] = len(routable)
    out['routable_ids'] = sorted(x for x in routable if x)
    out['loaded_but_unavailable'] = len(loaded_but_unavailable)
    out['loaded_but_unavailable_ids'] = sorted(
        x for x in loaded_but_unavailable if x)
    out['unauthorized'] = len(unauthorized)
    out['per_backend'] = per_backend
    out['placement_backends'] = placement_backends
    out['verdict'] = ('OK' if total and len(routable) == total
                      else 'DEGRADED')
    out['detail'] = ('%d 个模型里 **%d 个真能选出候选**' % (total, len(routable))
                     if total else '模型清单是空的')
    if loaded_but_unavailable:
        out['detail'] += '；⚠ **%d 个「加载着却不可路由」**（%s）' % (
            len(loaded_but_unavailable),
            '、'.join(out['loaded_but_unavailable_ids'][:4]))
    return out


def read_model_availability(ssh_alias=None, sock_rel=OMLXC_SOCK_REL,
                            timeout=90):
    """读 omlxcd 的**模型清单**（只读 `GET /api/v1/models`）—— 可路由模型数（§5.43）。

    ⚠ 这是**运行时**读数 ⇒ 读不到就是**不可判**，不是「0 个可路由」。
    ⚠ **只走 Unix socket + GET** ⇒ 不发网络请求、不触发按需加载。
    ⚠ `ssh_alias` 为空 ⇒ **读本机**；本机没有这个 socket ⇒ **不可判**
      （CI runner 上就是这样 ⇒ **不造假读数**）。
    """
    script = MODELS_SCRIPT
    if ssh_alias:
        cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
               ssh_alias, pick_remote_python(ssh_alias), '-', sock_rel]
        try:
            proc = _br.run_compat(cmd, input=script, capture_output=True,
                                  text=True, timeout=timeout)
        except (OSError, subprocess.SubprocessError) as exc:
            return summarize_model_availability(
                {'state': 'READ_ERROR', 'error': str(exc)[:120]})
        out = (proc.stdout or '').strip().splitlines()
    else:
        sock = os.path.expanduser(sock_rel)
        if not os.path.exists(sock):
            return summarize_model_availability(
                {'state': 'UNDECIDED',
                 'detail': '本机没有 %s ⇒ 可路由模型数**不可判**' % sock_rel})
        try:
            proc = _br.run_compat([pick_local_python(), '-B', '-c', script, sock],
                                  capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.SubprocessError) as exc:
            return summarize_model_availability(
                {'state': 'READ_ERROR', 'error': str(exc)[:120]})
        out = (proc.stdout or '').strip().splitlines()
    if not out:
        return summarize_model_availability(
            {'state': 'UNDECIDED', 'detail': '对机没有输出 ⇒ 不可判'})
    try:
        data = json.loads(out[-1])
    except ValueError:
        return summarize_model_availability(
            {'state': 'READ_ERROR', 'error': '解析失败'})
    return summarize_model_availability(data)


# ── 后端探活健康（§5.45）─────────────────────────────────────────────
#
# ⚠ **为什么需要这一层**：omlxcd 的 `_probe_backend` 在探活失败时调 `_fail_stale(backend.id)`，
#   ⇒ **该后端全部已加载 placement 一律 available=False** ⇒ **一票否决整个后端**。
#   而「可路由模型数」（§5.43）只告诉你**结果**（少了多少），**不告诉你「谁被判死了、为什么」**。
#   ⇒ 这一层直接读 daemon 自己的诊断缓存，把**判死的码**变成机检读数。
#
# ⚠ **两种「不可用」必须分开** —— 它们的处置完全相反：
#   · **后端级（kill）**：probe_failed / timeout / authorization_denied /
#     incompatible / unreachable / stale ⇒ **整个后端的落点全灭** ⇒ 要修后端
#   · **模型级（degrade）**：model_unavailable / generation_not_ready /
#     runtime_unknown / not_probed ⇒ 只有那一个模型不可用 ⇒ 要修模型或加载它
#
# ⚠ **只读**：只 `GET`（Unix socket）⇒ 不触发按需加载、不调任何写端点。

BACKEND_KILL_CODES = ('probe_failed', 'timeout', 'authorization_denied',
                      'incompatible', 'unreachable', 'stale')
MODEL_LEVEL_CODES = ('model_unavailable', 'generation_not_ready',
                     'runtime_unknown', 'not_probed')

DIAG_SCRIPT = r"""
import http.client, json, os, socket, sys

class UnixHTTP(http.client.HTTPConnection):
    def __init__(self, path, timeout=30):
        http.client.HTTPConnection.__init__(self, "localhost", timeout=timeout)
        self._unix_path = path

    def connect(self):
        self.sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self._unix_path)

sock_path = os.path.expanduser(sys.argv[1])


def _get(path):
    con = UnixHTTP(sock_path, timeout=30)
    con.request("GET", path)
    resp = con.getresponse()
    return json.loads(resp.read().decode("utf-8", "replace"))


try:
    nodes = _get("/api/v1/nodes")
except Exception as exc:
    print(json.dumps({"state": "READ_ERROR", "error": type(exc).__name__}))
    sys.exit(0)
items = (nodes.get("data") or {}).get("items")
if not isinstance(items, list):
    print(json.dumps({"state": "READ_ERROR", "error": "NO_ITEMS"}))
    sys.exit(0)
rows = []
for it in items:
    nid = it.get("id")
    rec = {"node_id": nid,
           "available": bool(it.get("available")),
           "loaded": bool(it.get("loaded")),
           "ready": bool(it.get("ready")),
           "authorized": bool(it.get("authorized")),
           "outcomes": []}
    try:
        diag = _get("/api/v1/nodes/%s/diagnostics" % nid)
        for o in ((diag.get("data") or {}).get("outcomes") or []):
            rec["outcomes"].append({"code": o.get("code"),
                                     "count": o.get("count")})
    except Exception as exc:
        rec["outcomes_error"] = type(exc).__name__
    rows.append(rec)
print(json.dumps({"state": "READ", "nodes": rows}, ensure_ascii=False))
"""


def summarize_backend_diagnostics(data):
    """节点诊断 → **后端级判死 vs 模型级降级**（§5.45，**纯函数**）。

    ⚠ **这是 §5.43 缺的那条读数**：可路由数只说「少了」，这里说「**谁被判死了、因为什么**」。
    ⚠ **只报，不拦** —— 这是**运行时**状态，不是配置漂移（同 §5.43 第 6 层的归属）。
    ⚠ **读不到 ⇒ 不可判**，不是「0 个后端死了」。
    ⚠ **不猜是哪个后端**：daemon 的诊断是**按节点聚合的码**，不带 `backend_id`
      ⇒ **指向具体后端仍是人工诊断**（§5.45 已查清：MBP 的 `lm_studio` 后端）。
    """
    if not isinstance(data, dict) or data.get('state') != 'READ':
        return {'state': (data or {}).get('state', 'UNKNOWN'),
                'detail': (data or {}).get('detail', '读不到'),
                'killed_backends': None, 'degraded_models': None,
                'killed_nodes': [], 'nodes': [], 'verdict': 'UNDECIDED'}
    nodes = data.get('nodes') or []
    killed = 0
    degraded = 0
    killed_nodes = []
    per_node = []
    for n in nodes:
        outcomes = {}
        for o in n.get('outcomes') or []:
            code = o.get('code')
            cnt = o.get('count')
            if not code or not isinstance(cnt, int):
                continue
            outcomes[code] = outcomes.get(code, 0) + cnt
        node_killed = sum(c for code, c in outcomes.items()
                          if code in BACKEND_KILL_CODES)
        node_degraded = sum(c for code, c in outcomes.items()
                            if code in MODEL_LEVEL_CODES)
        killed += node_killed
        degraded += node_degraded
        if node_killed:
            killed_nodes.append({
                'node_id': n.get('node_id'),
                'killed': node_killed,
                'codes': sorted(code for code in outcomes
                                if code in BACKEND_KILL_CODES)})
        per_node.append({'node_id': n.get('node_id'),
                         'outcomes': outcomes,
                         'killed': node_killed,
                         'degraded': node_degraded,
                         'available': bool(n.get('available'))})
    out = dict(data)
    out['nodes'] = per_node
    out['killed_backends'] = killed
    out['degraded_models'] = degraded
    out['killed_nodes'] = killed_nodes
    out['verdict'] = 'OK' if killed == 0 else 'DEGRADED'
    if killed:
        out['detail'] = ('⚠ **%d 个后端被判死**（%s）⇒ **它带走的全部落点都不可路由**'
                         % (killed,
                            '、'.join('%s:%s' % (n['node_id'], '/'.join(n['codes']))
                                      for n in killed_nodes)))
    else:
        out['detail'] = '没有后端被判死'
    return out


def read_backend_diagnostics(ssh_alias=None, sock_rel=OMLXC_SOCK_REL,
                              timeout=90):
    """读 omlxcd 的**节点诊断**（只读 `GET`）—— 后端探活健康（§5.45）。"""
    script = DIAG_SCRIPT
    if ssh_alias:
        cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
               ssh_alias, pick_remote_python(ssh_alias), '-', sock_rel]
        try:
            proc = _br.run_compat(cmd, input=script, capture_output=True,
                                  text=True, timeout=timeout)
        except (OSError, subprocess.SubprocessError) as exc:
            return summarize_backend_diagnostics(
                {'state': 'READ_ERROR', 'error': str(exc)[:120]})
        out = (proc.stdout or '').strip().splitlines()
    else:
        sock = os.path.expanduser(sock_rel)
        if not os.path.exists(sock):
            return summarize_backend_diagnostics(
                {'state': 'UNDECIDED',
                 'detail': '本机没有 %s ⇒ 后端探活健康**不可判**' % sock_rel})
        try:
            proc = _br.run_compat([pick_local_python(), '-B', '-c', script, sock],
                                  capture_output=True, text=True, timeout=timeout)
        except (OSError, subprocess.SubprocessError) as exc:
            return summarize_backend_diagnostics(
                {'state': 'READ_ERROR', 'error': str(exc)[:120]})
        out = (proc.stdout or '').strip().splitlines()
    if not out:
        return summarize_backend_diagnostics(
            {'state': 'UNDECIDED', 'detail': '对机没有输出 ⇒ 不可判'})
    try:
        data = json.loads(out[-1])
    except ValueError:
        return summarize_backend_diagnostics(
            {'state': 'READ_ERROR', 'error': '解析失败'})
    return summarize_backend_diagnostics(data)


# ── 端口归属（§5.41）：监听归属 / 服务归属 / 锚点表归属 ──────────────

ANCHOR_CONFIG = 'config/machine-anchors.json'
_IP_RE = re.compile(r'^\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}$')


def load_anchor_index(root, rel=ANCHOR_CONFIG):
    """读**机器锚点表**（§5.40）—— 端口声明的「归属机器」只能靠它。

    ⚠ 读不到 ⇒ **不可判**（返回空索引），不是「没有机器」。
    """
    text = _read(os.path.join(root, rel))
    if text is None:
        return {'error': '读不到 %s' % rel, 'by_asset': {}, 'source': rel,
                'state': 'UNREADABLE'}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'error': '解析 %s 失败: %s' % (rel, exc), 'by_asset': {},
                'source': rel, 'state': 'READ_ERROR'}
    by_asset = {}
    for a in data.get('anchors') or []:
        if not isinstance(a, dict):
            continue
        asset_id = a.get('asset_id')
        if not asset_id:
            continue
        eps = a.get('endpoints') or {}
        # ⚠⚠⚥ **2026-11-09 补** —— `endpoints.others` 在锚点表里有**两种形状**：
        #   ① `"others": ["192.168.77.103", …]`（纯地址串）
        #   ② `"others": [{"kind": "tailscale", "endpoint": "100.124.50.75"}]`（带 kind）
        #   ⇒ 旧实现只认 ① ⇒ ⇒ ② 的那台机器的地址**根本没进端点集合**
        #   ⇒ ⇒ 它的端口只要绑在那个地址上就会被判成「绑在别的机器上」⇒ ⇒ **假红**。
        others = []
        for e in (eps.get('others') or []):
            if isinstance(e, dict):
                val = e.get('endpoint')
            else:
                val = e
            if val:
                others.append(val)
        by_asset[asset_id] = {
            'anchor_id': a.get('anchor_id'), 'asset_id': asset_id,
            'hostname': a.get('hostname'), 'domain': a.get('domain'),
            'primary': eps.get('primary'),
            'endpoints': [e for e in ([eps.get('primary')] + others) if e],
        }
    return {'error': None, 'by_asset': by_asset, 'source': rel,
            'state': 'READ', 'count': len(by_asset)}


def attribute_ports(ports, anchor_index):
    """端口声明 → **归属机器**（§5.41）。

    **三层归属，别混**：
      * **监听归属** ＝ 这个端口在哪台机器上 bind
      * **服务归属** ＝ 真正提供服务的是哪台（**转发端口两者不同**）
      * **锚点表归属** ＝ 这台机器在系统里是谁

    **判据边界**：**矛盾判红、缺口只报告**（读不到 ≠ 不存在）。

    ⚠⚠⚥ **2026-11-09 补一个轴** ——「同一服务多机各一份」以前**只数声明**：
      * `service_instances` / `multi_instance_services` ⇒ **声明面**（谁**登记**了这个服务）
      * `active_service_instances` / `active_multi_instance_services` ⇒ **在跑面**
        （谁的登记状态是 `active` ⇒ 即**实测在监听**）
    ⇒ ⇒ 为什么必须分开：单位实验网那台（`unit-studio`）本轮登记了 `omlx:8000`
      但实测**端口不在监听**（`inactive`）⇒ ⇒ 只数声明会把它算成
      「多一份在跑的 omlx」⇒ ⇒ **读到 ≠ 生效** ⇒ ⇒ **治理读数会被计划态撑大**。
    """
    rows = []
    drift = []
    gaps = []
    fanout = {}
    active_fanout = {}
    seen = {}
    for p in ports or []:
        asset_id = p.get('asset_id')
        service = p.get('service')
        port = p.get('port')
        status = p.get('status')
        machine = (anchor_index or {}).get(asset_id)
        row = {'asset_id': asset_id, 'service': service, 'port': port,
               'bind': p.get('bind'), 'status': status,
               'verdict': 'CONSISTENT', 'problems': []}
        if machine is None:
            row['verdict'] = 'UNVERIFIABLE'
            row['problems'].append('asset_unknown')
            gaps.append({'kind': 'port_asset_unknown',
                         'detail': '%s:%s 的 asset_id=%s 不在机器锚点表里 ⇒ 归属**不可判**'
                                   % (asset_id, port, asset_id)})
        else:
            row['machine'] = machine.get('anchor_id')
            row['hostname'] = machine.get('hostname')
            bind = p.get('bind') or ''
            if bind in ('*', '0.0.0.0', '::'):
                # ⚠⚠⚥ **全接口绑定** ⇒ ⇒ **不指向任何一台具体机器**
                #   ⇒ ⇒ 监听归属**不可核** ⇒ ⇒ 判矛盾就是**假红**（同回环）。
                #   ⚠ 2026-11-09 实测踩到：`0.0.0.0` 被当成「绑在别的机器上」
                #   ⇒ ⇒ 旧实现只把 `*` 放过去、没把 `0.0.0.0` 放过去 ⇒ ⇒ **同一个意思两种判**。
                row['problems'].append('bind_any')
                gaps.append({'kind': 'port_bind_any',
                             'detail': '%s:%s 绑在全接口 %s ⇒ 不指向任何一台具体机器 ⇒ '
                                       '监听归属**不可核**' % (asset_id, port, bind)})
            elif _IP_RE.match(bind):
                if bind in ('127.0.0.1', '::1'):
                    # ⚠ **回环绑定不指向任何一台具体机器** ⇒ 只能判「不可核」，
                    #    **判矛盾就是假红**（§5.41 自身抓到的错判）。
                    row['problems'].append('bind_loopback')
                    gaps.append({'kind': 'port_bind_loopback',
                                 'detail': '%s:%s 绑在回环 %s ⇒ 监听归属只能靠登记本身，'
                                           '**不可核**' % (asset_id, port, bind)})
                elif bind not in machine.get('endpoints') or []:
                    row['verdict'] = 'CONFLICT'
                    row['problems'].append('bind_machine_conflict')
                    drift.append({
                        'kind': 'port_bind_machine_conflict',
                        'detail': '%s:%s 登记为 %s 的端口，bind=%s 却不在该机的端点集合 %s 里'
                                  % (asset_id, port, asset_id, bind,
                                     machine.get('endpoints'))})
            forward = p.get('forward_to')
            if forward:
                target = str(forward).split(':')[0]
                if target not in (anchor_index or {}):
                    row['problems'].append('forward_target_unknown')
                    gaps.append({'kind': 'port_forward_target_unknown',
                                 'detail': '%s:%s 转发到 %s，目标机器不在锚点表里 ⇒ 服务归属**不可判**'
                                           % (asset_id, port, forward)})
                else:
                    row['forward_to'] = forward
                    row['service_machine'] = anchor_index[target].get('anchor_id')
                    if row['verdict'] == 'CONSISTENT':
                        row['verdict'] = 'FORWARDED'
        key = (asset_id, port)
        if key in seen and seen[key] != service:
            drift.append({'kind': 'port_declared_twice',
                          'detail': '%s:%s 同时登记为 %s 与 %s'
                                    % (asset_id, port, seen[key], service)})
        seen.setdefault(key, service)
        fanout.setdefault(service, []).append(asset_id)
        # ⚠ **只有 `active` 才算「在跑」** —— `inactive` / `unreachable` /
        #   **缺 status**（读不到）⇒ 一律**不算在跑**（读不到 ≠ 生效）。
        if status == 'active':
            active_fanout.setdefault(service, []).append(asset_id)
        rows.append(row)
    instances = {svc: sorted(set(assets)) for svc, assets in fanout.items()}
    multi = {svc: assets for svc, assets in instances.items() if len(assets) > 1}
    active_instances = {svc: sorted(set(assets)) for svc, assets in active_fanout.items()}
    active_multi = {svc: assets for svc, assets in active_instances.items() if len(assets) > 1}
    return {'rows': rows, 'drift': drift, 'gaps': gaps,
            'total': len(rows),
            'attributed': sum(1 for r in rows if r.get('machine')),
            'unverifiable': sum(1 for r in rows if r['verdict'] == 'UNVERIFIABLE'),
            'forwarded': sum(1 for r in rows if r.get('forward_to')),
            'service_instances': instances,
            'multi_instance_services': multi,
            'multi_instance_count': len(multi),
            'active_service_instances': active_instances,
            'active_multi_instance_services': active_multi,
            'active_multi_instance_count': len(active_multi)}


# ── 采集（同一份脚本，本机与对机） ──────────────────────────────────

# 对机上**选一个带 tomllib 的解释器** —— 系统 python3 可能是 3.9（无 tomllib），
# 那会让路由表整段读不到（**读不到 ≠ 路由表是空的**）。
PICK_PYTHON = (
    'for p in /opt/homebrew/bin/python3 '
    '/opt/homebrew/opt/python@3.13/bin/python3 '
    '/opt/homebrew/opt/python@3.12/bin/python3 '
    '/usr/local/bin/python3 /usr/bin/python3 python3; do '
    '"$p" -c "import tomllib" >/dev/null 2>&1 && { echo "$p"; exit 0; }; '
    'done; echo python3'
)

_PYTHON_CACHE = {}

# ⚠⚠⚠ **本机**也选一个带 `tomllib` 的解释器（§5.52）——
# 对机早就有了（`pick_remote_python`），**本机却没有** ⇒ **尺子不对称**：
# MBP 的**系统 `python3` 是 3.9**（无 `tomllib`）⇒ 用它跑探针 ⇒
# **路由表整段读不到**（`NO_TOMLLIB`）⇒ 而**探针自己不会红** ⇒ **静默降级**
# ⇒ 「读不到」被当成了「没有」⇒ **又一处「声明与执行之间的缝隙」**。
# ⇒ 本机与对机**用同一把尺子**。
LOCAL_PYTHON_CANDIDATES = (
    '/opt/homebrew/bin/python3',
    '/opt/homebrew/opt/python@3.13/bin/python3',
    '/opt/homebrew/opt/python@3.12/bin/python3',
    '/opt/homebrew/opt/python@3.11/bin/python3',
    '/usr/local/bin/python3',
    '/usr/bin/python3',
)

_LOCAL_PYTHON = None


def _has_tomllib(interp):
    """这个解释器**能不能** `import tomllib`（探针的路由表层硬依赖它）。"""
    try:
        proc = _br.run_compat([interp, '-c', 'import tomllib'],
                              capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return False
    return proc.returncode == 0


def pick_local_python(candidates=None, has_tomllib=None):
    """本机上带 `tomllib` 的解释器（找不到就退回 `sys.executable`）。

    ⚠⚠ **为什么要有这个**（§5.52）：MBP 的**系统 `python3` 是 3.9**（无 `tomllib`）
    ⇒ 探针用它跑本机脚本 ⇒ **路由表整段读不到**（`NO_TOMLLIB`）
    ⇒ **探针不会红** ⇒ **静默降级** ⇒ 「读不到」被当成「没有」。

    ⚠ **两个参数都能注入** ⇒ 单测可以**不依赖本机到底装了哪些 python**。
    ⚠ **退回 `sys.executable` 而不是报错** ⇒ 真的一个都没有时，仍是**明确的
    `NO_TOMLLIB` 不可判**（而不是把探针整段打挂）。
    """
    default_path = candidates is None and has_tomllib is None
    if default_path:
        global _LOCAL_PYTHON
        if _LOCAL_PYTHON is not None:
            return _LOCAL_PYTHON
    cands = list(LOCAL_PYTHON_CANDIDATES if candidates is None else candidates)
    check = _has_tomllib if has_tomllib is None else has_tomllib
    chosen = sys.executable
    if not check(chosen):
        for cand in cands:
            if os.path.exists(cand) and check(cand):
                chosen = cand
                break
    if default_path:
        _LOCAL_PYTHON = chosen
    return chosen


def pick_remote_python(alias):
    """对机上带 `tomllib` 的解释器（找不到就退回 `python3`）。"""
    if alias in _PYTHON_CACHE:
        return _PYTHON_CACHE[alias]
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
           alias, PICK_PYTHON]
    try:
        proc = _br.run_compat(cmd, capture_output=True, text=True, timeout=30)
        out = (proc.stdout or '').strip().splitlines()
        chosen = out[-1].strip() if out and out[-1].strip() else 'python3'
    except (OSError, subprocess.SubprocessError):
        chosen = 'python3'
    _PYTHON_CACHE[alias] = chosen
    return chosen


def collect_host(ssh_alias=None, timeout=120):
    """在**采集宿主**上跑那份固定只读脚本。

    本机与对机**走同一段脚本**（stdin 喂入）—— 测量逻辑只有一份，
    不会因为「本地版和远端版不一样」而对不上。
    """
    script = COLLECT_SCRIPT.replace('GATEWAY_HINT', repr(GATEWAY_PROCESS_HINT)) \
                           .replace('KEYCHAIN_SERVICE', repr(KEYCHAIN_SERVICE)) \
                           .replace('FINGERPRINT', str(FINGERPRINT_LEN))
    if ssh_alias:
        cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
               ssh_alias, pick_remote_python(ssh_alias), '-']
    else:
        cmd = [pick_local_python(), '-']
    try:
        proc = _br.run_compat(cmd, input=script, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return {'measured': False, 'error': '采集失败: %s' % exc, 'data': None,
                'host': ssh_alias or 'localhost'}
    out = (proc.stdout or '').strip()
    if proc.returncode != 0 or not out:
        return {'measured': False,
                'error': '采集脚本失败 rc=%s stderr=%s'
                         % (proc.returncode, (proc.stderr or '').strip()[:200]),
                'data': None, 'host': ssh_alias or 'localhost'}
    try:
        data = json.loads(out.splitlines()[-1])
    except ValueError as exc:
        return {'measured': False, 'error': '解析采集输出失败: %s' % exc,
                'data': None, 'host': ssh_alias or 'localhost'}
    return {'measured': True, 'error': None, 'data': data,
            'host': ssh_alias or 'localhost'}


# ── 端点实测（fleet 模式，只发 GET） ───────────────────────────────

ENDPOINT_SCRIPT = r'''
import json, urllib.request, urllib.error
# URL 列表**填进脚本体** —— `python3 -` 的 stdin 是程序本身，不能再喂数据；
# 而且远端 zsh 会把 `[...]` 当 glob 展开（实测 `bad pattern`）。
URLS = __URLS__
out = []
for url in URLS:
    rec = {"url": url, "state": None, "models": None, "model_ids": [],
           "inventory_state": None, "inventory": []}
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/v1/models", timeout=8) as r:
            data = json.loads(r.read(2000000).decode("utf-8", "replace"))
        items = data.get("data") if isinstance(data, dict) else None
        ids = [str(m.get("id")) for m in (items or [])
               if isinstance(m, dict) and m.get("id")]
        rec["state"] = "READ"
        rec["models"] = len(ids)
        rec["model_ids"] = ids
    except urllib.error.HTTPError as e:
        rec["state"] = "HTTP_ERROR"
        rec["http_status"] = e.code
    except Exception as e:
        rec["state"] = "UNREACHABLE"
        rec["error"] = type(e).__name__
    # ── 库存清单（只发 GET）────────────────────────────────────────
    # `/v1/models` 在 LM Studio 上**只列已加载**的模型；
    # `/api/v1/models` 列**已下载**的。两者之差 = 「装了但没加载」。
    # 没有这个接口的后端（Ollama 等）⇒ served 清单就是全部。
    try:
        with urllib.request.urlopen(url.rstrip("/") + "/api/v1/models", timeout=8) as r:
            inv = json.loads(r.read(16000000).decode("utf-8", "replace"))
        items2 = inv.get("models") if isinstance(inv, dict) else None
        keys = [str(m.get("key")) for m in (items2 or [])
                if isinstance(m, dict) and m.get("key")]
        rec["inventory_state"] = "READ"
        rec["inventory"] = keys
    except Exception:
        rec["inventory_state"] = "NONE"
        rec["inventory"] = []
    out.append(rec)
print(json.dumps(out))
'''


# ── 第 10 层：上下文承诺层（§5.73）────────────────────────────────
#
# ⚠⚠⚠ **为什么必须有这一层**（§5.70 修完 lm_studio 之后才发现）：
#   §5.70 把「承诺」与「实到」并到了**同一个函数**上（`domain/context.py`），
#   但那只覆盖了**三条后端路径里的一条**：
#
#   | kind        | 客户端能控制上下文吗 | 实到从哪来 |
#   |-------------|----------------------|-----------|
#   | lm_studio   | ✅ `-c`（本地直跑/SSH 都传） | `-c` 真的传下去 ⇒ 承诺 = 实到 |
#   | ollama      | ❌ **从不设 `options.num_ctx`** | **ollama 自己算的默认值** |
#   | omlx_app    | ❌ **load 端点没有 body 参数** | app 自己的引擎窗口 |
#
#   ⇒ ⇒ **同一个承诺（32768），三条路径三个实到**；
#   ⇒ ⇒ 而 **ollama 的实到由「那台机器有多少 VRAM」决定**
#   （MBP `112.0 GiB ⇒ default_num_ctx=262144`；mini `17.8 GiB ⇒ 4096`）
#   ⇒ ⇒ **一份配置跨机用 ⇒ 同一个承诺在两台机器上是两个相反的实到**。
#
# ⚠ **这一层的三个「不」**：
#   ① **不硬编码算法** —— 承诺值由**已装的** `omlxc/domain/context.py` 里的
#      `effective_context_limit()` 算出来（importlib 直接加载那个文件）
#      ⇒ ⇒ **与运行时逐位同源** ⇒ 上游改了这里自动跟上（零漂移）。
#   ② **不硬编码判定** —— 「客户端能不能控制上下文」**从已装适配器源码用 `ast` 推导**
#      ⇒ ⇒ 上游改了适配器，这里自动跟上；⇒ ⇒ 而且**不会被注释或字符串骗**（§5.68 的教训）。
#   ③ **不发 POST** —— 原生面全走 GET（`/api/v1/models` · `/api/tags` · `/api/ps`）。
#
# ⚠ **归位纪律（§5.72）**：这一层**只测「读到路由表的那台机器」上的端点**。
#   远端端点（y7000p / mini）的「实到」**必须在对机测** ⇒ 本层报**不可判**，
#   不拿本机读数冒充对机的（§5.15 第十六例）。
CONTEXT_SCRIPT = r'''
"""§5.73 第 10 层：上下文承诺层 —— **只读**。

只读边界：配置文件（只读）· 已装 omlcx 源码（只读 · ast 判定）·
HTTP（**只发 GET**）· `lms ps --json`（只读）· ollama 服务端日志（只读）。
"""
import ast
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import urllib.request

# ⚠⚠⚠ **只读边界**：`importlib` 加载 `domain/context.py` 时**默认会写 `__pycache__`**
#   ⇒ 那等于**往已装的包里写文件** ⇒ 违反这一层的只读契约（§5.63）⇒ 必须关掉。
sys.dont_write_bytecode = True

CONFIG = sys.argv[1]
SITE_GLOB = sys.argv[2]
TIMEOUT = float(sys.argv[3]) if len(sys.argv) > 3 else 15.0

out = {
    "state": "READ",
    "config": CONFIG,
    "site": None,
    "default_context_limit": None,
    "algorithm": "effective_context_limit",
    "algorithm_source": None,
    "adapters": {},
    "guard": {},
    "placements": [],
    "errors": [],
}


def err(msg):
    if len(out["errors"]) < 20:
        out["errors"].append(str(msg)[:200])


def read_text(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except Exception as exc:
        err("读不到 %s: %s" % (path, type(exc).__name__))
        return None


def parse(src):
    if not src:
        return None
    try:
        return ast.parse(src)
    except SyntaxError as exc:
        err("源码解析失败: %s" % exc)
        return None


def find_fn(tree, name):
    """按名字找函数 —— ⚠ **`async def` 是 `AsyncFunctionDef`，不是 `FunctionDef`**
    （§5.73 实测踩到：只认 `FunctionDef` ⇒ `async def _change_model_state` 整个找不到
    ⇒ 「端点收不收 body」判成「判不出」⇒ **一个假的不可判**）。
    """
    if tree is None:
        return None
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and node.name == name:
            return node
    return None


def dict_keys(fn):
    """函数体内**所有 Dict 字面量**的常量字符串键（**ast**，不看注释/字符串）。"""
    keys = set()
    if fn is None:
        return keys
    for node in ast.walk(fn):
        if isinstance(node, ast.Dict):
            for key in node.keys:
                if isinstance(key, ast.Constant) and isinstance(key.value, str):
                    keys.add(key.value)
    return keys


def has_const(fn, value):
    """函数体内是否出现某个字符串常量（**ast**，不看注释/字符串里的同形文本）。"""
    if fn is None:
        return False
    for node in ast.walk(fn):
        if isinstance(node, ast.Constant) and node.value == value:
            return True
    return False


def send_payload_empty(fn):
    """`_send(..., payload={})` ⇒ **端点不接受 body** ⇒ 上下文不可控。

    返回 True / False / None（判不出）。
    """
    if fn is None:
        return None
    for node in ast.walk(fn):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "_send":
            for kw in node.keywords:
                if kw.arg == "payload":
                    if isinstance(kw.value, ast.Dict):
                        return len(kw.value.keys) == 0
                    return False
    return None


def names_in(fn):
    """函数体内被引用的标识符/属性名集合（**ast**）。"""
    names = set()
    if fn is None:
        return names
    for node in ast.walk(fn):
        if isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Attribute):
            names.add(node.attr)
    return names


# ── ① 已装包的位置 ────────────────────────────────────────────────
sites = sorted(glob.glob(os.path.expanduser(SITE_GLOB)))
if not sites:
    out["state"] = "NO_SITE"
    out["detail"] = "已装 omlcx 找不到：%s" % SITE_GLOB
    print(json.dumps(out))
    sys.exit(0)
site = sites[-1]
out["site"] = site

pkg = os.path.join(site, "omlxc")
out["pkg"] = pkg

# ── ② 承诺的唯一真源：**直接加载已装的** `domain/context.py` ──────
ctx_path = os.path.join(pkg, "domain", "context.py")
if os.path.exists(ctx_path):
    try:
        spec = importlib.util.spec_from_file_location("_omlxc_ctx", ctx_path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        out["algorithm_source"] = ctx_path
        out["default_context_limit"] = getattr(mod, "DEFAULT_CONTEXT_LIMIT", None)
        effective = getattr(mod, "effective_context_limit", None)
    except Exception as exc:
        err("加载 domain/context.py 失败: %s" % type(exc).__name__)
        effective = None
else:
    err("没有 domain/context.py：%s" % ctx_path)
    effective = None

if not callable(effective):
    out["state"] = "NO_ALGORITHM"
    out["detail"] = "读不到 `effective_context_limit` ⇒ **承诺层不可判**"
    print(json.dumps(out))
    sys.exit(0)

# ── ③ 静态能力层：**从已装适配器源码用 ast 推导** ─────────────────
# lm_studio：`lms load` 的 argv 里带 `-c` ⇒ 客户端**能**控制上下文
lm_facts = {"state": "UNREADABLE"}
lm_src = read_text(os.path.join(pkg, "adapters", "lmstudio.py"))
lm_tree = parse(lm_src)
if lm_tree is not None:
    lm_facts["state"] = "READ"
    lm_facts["path"] = os.path.join(pkg, "adapters", "lmstudio.py")
    lm_facts["sends_context_flag"] = has_const(find_fn(lm_tree, "_load_arguments"), "-c")
    lm_facts["client_controls_context"] = lm_facts["sends_context_flag"]
    lm_facts["evidence"] = ("`_load_arguments` 的 argv 里出现常量 '-c'"
                            if lm_facts["sends_context_flag"]
                            else "⚠ `_load_arguments` 里**没有** '-c' ⇒ 客户端控制不了上下文")
out["adapters"]["lm_studio"] = lm_facts

# ollama：chat payload / load payload 里**有没有** `num_ctx`
ol_facts = {"state": "UNREADABLE"}
ol_src = read_text(os.path.join(pkg, "adapters", "ollama.py"))
ol_tree = parse(ol_src)
if ol_tree is not None:
    ol_facts["state"] = "READ"
    ol_facts["path"] = os.path.join(pkg, "adapters", "ollama.py")
    chat_keys = dict_keys(find_fn(ol_tree, "_chat_payload"))
    load_keys = dict_keys(find_fn(ol_tree, "_change_model_state"))
    ol_facts["num_ctx_in_chat"] = "num_ctx" in chat_keys
    ol_facts["num_ctx_in_load"] = "num_ctx" in load_keys
    ol_facts["client_controls_context"] = bool(
        ol_facts["num_ctx_in_chat"] or ol_facts["num_ctx_in_load"])
    ol_facts["reads_native_context"] = has_const(find_fn(ol_tree, "_inventory"), "context_length")
    ol_facts["native_context_key"] = "context_length"
    ol_facts["evidence"] = (
        "chat payload 的 options %s num_ctx；load payload %s num_ctx"
        % ("**含**" if ol_facts["num_ctx_in_chat"] else "**不含**",
           "**含**" if ol_facts["num_ctx_in_load"] else "**不含**"))
out["adapters"]["ollama"] = ol_facts

# omlx_app：load 请求的 payload 是不是空的 ⇒ 端点收不收 body
om_facts = {"state": "UNREADABLE"}
om_src = read_text(os.path.join(pkg, "adapters", "omlx_app.py"))
om_tree = parse(om_src)
if om_tree is not None:
    om_facts["state"] = "READ"
    om_facts["path"] = os.path.join(pkg, "adapters", "omlx_app.py")
    empty = send_payload_empty(find_fn(om_tree, "_change_model_state"))
    om_facts["load_payload_empty"] = empty
    om_facts["client_controls_context"] = False if empty is True else None
    om_facts["evidence"] = (
        "load 端点的 payload 是**空字典** ⇒ 端点不接受 body ⇒ 上下文不可控"
        if empty is True else
        ("load 端点的 payload **非空** ⇒ 也许能传" if empty is False else "判不出"))
out["adapters"]["omlx_app"] = om_facts

# 内存守卫：`_memory_admitted` 里**有没有**引用 context ⇒ KV cache 在不在预算里
gd_facts = {"state": "UNREADABLE"}
gd_src = read_text(os.path.join(pkg, "daemon", "composition.py"))
gd_tree = parse(gd_src)
if gd_tree is not None:
    gd_facts["state"] = "READ"
    gd_facts["path"] = os.path.join(pkg, "daemon", "composition.py")
    guard_names = names_in(find_fn(gd_tree, "_memory_admitted"))
    requirements_names = names_in(
        find_fn(gd_tree, "_backend_memory_requirements"))
    calls_estimator = "estimate_kv_cache_mb" in guard_names | requirements_names
    direct_context = any("context" in n.lower() for n in guard_names)
    gd_facts["direct_context"] = direct_context
    gd_facts["calls_kv_estimator"] = calls_estimator
    gd_facts["accounts_for_context"] = direct_context or calls_estimator
    gd_facts["evidence"] = (
        "`_memory_admitted` 里**没有**引用 context ⇒ **KV cache 不在预算里**"
        if not gd_facts["accounts_for_context"]
        else "`_memory_admitted` 通过 KV estimator 引用 context ⇒ 守卫已计入上下文"
        if calls_estimator else
        "`_memory_admitted` 里引用了 context ⇒ 守卫已计入上下文")
out["guard"] = gd_facts

# ── ④ 读配置（只读）──────────────────────────────────────────────
try:
    import tomllib
except ImportError:
    out["state"] = "NO_TOMLLIB"
    out["detail"] = "这台机器的 python 没有 tomllib ⇒ 配置读不到"
    print(json.dumps(out))
    sys.exit(0)

try:
    with open(CONFIG, "rb") as fh:
        cfg = tomllib.load(fh)
except Exception as exc:
    out["state"] = "NO_CONFIG"
    out["detail"] = "配置读不到：%s" % type(exc).__name__
    print(json.dumps(out))
    sys.exit(0)

backends = {}
for b in (cfg.get("backends") or []):
    if isinstance(b, dict) and b.get("id"):
        backends[b["id"]] = b
placements = [p for p in (cfg.get("placements") or []) if isinstance(p, dict)]
out["placement_total"] = len(placements)
out["backend_total"] = len(backends)

# ── ⑤ 原生面（**只发 GET**）────────────────────────────────────────
def get_json(url):
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
            return json.loads(resp.read(16_000_000).decode("utf-8", "replace"))
    except Exception as exc:
        err("GET %s 失败: %s" % (url, type(exc).__name__))
        return None


native = {}      # (kind, base_url) -> {model_key: native_context}
for bid, b in sorted(backends.items()):
    kind = b.get("kind")
    base = b.get("base_url")
    if not kind or not base:
        continue
    key = (kind, base)
    if key in native:
        continue
    if kind == "lm_studio":
        doc = get_json(base.rstrip("/") + "/api/v1/models")
        items = (doc or {}).get("models") if isinstance(doc, dict) else None
        table = {}
        for it in (items or []):
            if not isinstance(it, dict):
                continue
            mk = it.get("key")
            mc = it.get("max_context_length")
            if mk and isinstance(mc, int) and not isinstance(mc, bool) and mc > 0:
                table[str(mk)] = mc
        native[key] = table
    elif kind == "ollama":
        doc = get_json(base.rstrip("/") + "/api/tags")
        items = (doc or {}).get("models") if isinstance(doc, dict) else None
        table = {}
        for it in (items or []):
            if not isinstance(it, dict):
                continue
            mk = it.get("name") or it.get("model")
            # ⚠⚠⚠ **差一层**（§5.73）：ollama 把 `context_length` 放在
            #   **`details.context_length`**，而适配器读的是**顶层** ⇒ 永远读不到。
            det = it.get("details")
            mc = (det or {}).get("context_length") if isinstance(det, dict) else None
            if mk and isinstance(mc, int) and not isinstance(mc, bool) and mc > 0:
                table[str(mk)] = mc
        native[key] = table
    else:
        # omlx_app：原生面要 API key ⇒ 本层**不碰** ⇒ 原生上限不可判
        native[key] = None

# ── ⑥ 实到（只读；**只测本机端点** —— 远端必须在对机测）──────────
actual = {}      # (kind, base_url) -> {model_key: actual_context} or None
actual_source = {}

# lm_studio：`lms ps --json`（**绝对路径**，相对路径 launchd 找不到）
for bid, b in sorted(backends.items()):
    if b.get("kind") != "lm_studio":
        continue
    key = ("lm_studio", b.get("base_url"))
    if key in actual:
        continue
    lms = b.get("lms_executable")
    if not lms or not str(lms).startswith("/"):
        actual[key] = None
        actual_source[key] = "no_lms_executable"
        continue
    try:
        proc = subprocess.run([str(lms), "ps", "--json"], capture_output=True,
                              text=True, timeout=TIMEOUT)
        doc = json.loads(proc.stdout or "[]")
    except Exception as exc:
        err("lms ps 失败: %s" % type(exc).__name__)
        actual[key] = None
        actual_source[key] = "lms_ps_failed"
        continue
    items = doc if isinstance(doc, list) else (
        (doc.get("models") or doc.get("items") or []) if isinstance(doc, dict) else [])
    table = {}
    for it in items:
        if not isinstance(it, dict):
            continue
        ident = it.get("identifier")
        cl = it.get("contextLength")
        if ident and isinstance(cl, int) and not isinstance(cl, bool) and cl > 0:
            table[str(ident)] = cl
    actual[key] = table
    actual_source[key] = "lms_ps"

# ollama：`/api/ps`（已加载的实到）＋ 服务端日志的 `default_num_ctx`（未加载时的实到）
for bid, b in sorted(backends.items()):
    if b.get("kind") != "ollama":
        continue
    key = ("ollama", b.get("base_url"))
    if key in actual:
        continue
    doc = get_json(b.get("base_url", "").rstrip("/") + "/api/ps")
    items = (doc or {}).get("models") if isinstance(doc, dict) else None
    table = {}
    for it in (items or []):
        if not isinstance(it, dict):
            continue
        nm = it.get("name") or it.get("model")
        cl = it.get("context_length")
        if nm and isinstance(cl, int) and not isinstance(cl, bool) and cl > 0:
            table[str(nm)] = cl
    actual[key] = table
    actual_source[key] = "api_ps"

# ollama 服务端算出来的默认窗口（**日志里写着**；未加载时也能判）
server_default = {}
for path in (os.path.expanduser("~/.ollama/logs/server.log"),):
    txt = read_text(path)
    if not txt:
        continue
    hits = re.findall(r"default_num_ctx=(\d+)", txt)
    if hits:
        server_default["value"] = int(hits[-1])
        server_default["source"] = path
    break
out["ollama_server_default"] = server_default

# ── ⑦ 逐落点算「承诺 vs 实到」─────────────────────────────────────
ceiling = out["default_context_limit"]
for pl in placements:
    bid = pl.get("backend_id")
    b = backends.get(bid, {})
    kind = b.get("kind")
    base = b.get("base_url")
    bm = pl.get("backend_model_id")
    declared = pl.get("context_limit")
    nkey = (kind, base)
    nat = (native.get(nkey) or {}) if native.get(nkey) is not None else {}
    nat_val = nat.get(str(bm)) if bm else None
    try:
        promise = int(effective(declared if declared is not None else None,
                                nat_val, ceiling=ceiling))
    except Exception as exc:
        err("算承诺失败: %s" % type(exc).__name__)
        promise = None
    controls = (out["adapters"].get(kind) or {}).get("client_controls_context")
    item = {
        "placement_id": pl.get("id"),
        "backend_id": bid,
        "kind": kind,
        "base_url": base,
        "backend_model_id": bm,
        "declared": declared,
        "native": nat_val,
        "promise": promise,
        "client_controls_context": controls,
        "actual": None,
        "actual_source": None,
        # ⚠⚠⚠ **§5.74**：服务器自己算的默认窗口 —— **只有在客户端控制不了上下文时
        #   才是「实到」**；客户端可控时它是**反事实**（见下面的分支）。
        "counterfactual_default": None,
        "verdict": "UNDECIDABLE",
        "detail": "",
    }
    # 实到：**本机端点**才可判（远端必须在对机测 ⇒ §5.72 的归位纪律）
    local = base is not None and (
        base.startswith("http://127.0.0.1") or base.startswith("http://localhost"))
    item["measured_on_this_host"] = bool(local)
    if kind == "ollama" and not local:
        item["detail_hint"] = "远端 ollama 端点 ⇒ 实到必须在对机测 ⇒ 不可判"
    elif kind == "lm_studio" and not local:
        item["detail_hint"] = "远端 LM Studio 端点 ⇒ 实到必须在对机测 ⇒ 不可判"
    else:
        table = actual.get(nkey)
        if table is None:
            item["detail_hint"] = "实到读不到 ⇒ 不可判"
        else:
            val = table.get(str(bm)) if bm else None
            if val is None and kind == "ollama" and server_default.get("value"):
                # ⚠⚠⚠ **§5.74：这里原先有一处「假红」的来源** ——
                #   原实现把「服务器自己算的默认窗口」直接当成**实到**。
                #   ⚠ **那在 PR 103 之前是对的**（客户端从不发 num_ctx ⇒ 实到确实由
                #   服务器默认值决定），**在 PR 103 之后是错的** ——
                #   适配器**每次都显式下发 `options.num_ctx`** ⇒
                #   ⇒ **服务器默认值根本不会被使用** ⇒ 那是**反事实**。
                #   实测（MBP 视角，2026-10-24）：承诺 4096 vs 服务器默认 262144
                #   ⇒ 误报 **2 条 `PROMISE_UNDER`**（假红）。
                #   ⇒ ⇒ **「探针的能力模型必须跟得上运行时的能力模型」**
                #   （推广规则第一百六十版，§5.72）的**又一次复发**。
                if controls:
                    # 客户端**能**控制 ⇒ 真正的实到只能来自**服务器上的实况**
                    # （`/api/ps` = 已加载模型的真实窗口）⇒ 没加载 ⇒ **不可判**。
                    item["actual_source"] = "not_loaded_client_controls"
                    item["counterfactual_default"] = server_default["value"]
                    item["detail_hint"] = (
                        "模型未加载 ⇒ 实到读不到 ⇒ 不可判；"
                        "⚠ 客户端已显式下发 num_ctx ⇒ 服务器的默认窗口（%d）"
                        "**是反事实**，不会被使用"
                        % server_default["value"])
                else:
                    # 客户端**控制不了** ⇒ 实到**由服务器默认值决定** ⇒ 那是真的实到。
                    val = min(server_default["value"], nat_val) if nat_val else server_default["value"]
                    item["actual_source"] = "server_log_default"
            elif val is not None:
                item["actual_source"] = actual_source.get(nkey)
            if val is None:
                item["detail_hint"] = "实到读不到 ⇒ 不可判"
            else:
                item["actual"] = val
    # ⚠ **判定在父进程做**（远端只采集事实）—— 与本探针其他层同一个分工。
    item["verdict"] = None
    out["placements"].append(item)

print(json.dumps(out))
'''


def judge_context(item, controls=None):
    """逐落点判定 —— **纯函数**（§5.73）。

    ⚠ **顺序很重要**：先问「客户端能不能控制上下文」——
      **不能控制 ⇒ 承诺与实到之间没有契约** ⇒ 报 `NOT_CONTROLLABLE`，
      而不是拿两个碰巧相等的数报 `MATCH`。
    ⚠ **「没判过」必须写成「没判过」**（推广规则第一百六十二版）：
      `UNDECIDABLE`（读不到）≠ `NOT_CONTROLLABLE`（判了，判出没有契约）。
    """
    if controls is None:
        controls = item.get('client_controls_context')
    promise = item.get('promise')
    actual = item.get('actual')
    # ⚠⚠⚠ **顺序有讲究**：
    #   ① **结构性**结论优先 —— 「客户端根本控制不了上下文」这件事
    #      **与实到在哪台机器上量无关** ⇒ 它比任何测量问题都更硬、更可行动。
    #   ② 归位纪律（§5.72）只影响**能不能拿两个数比** ⇒ 放在后面。
    if controls is False:
        return ('NOT_CONTROLLABLE',
                '⚠ **客户端控制不了上下文** ⇒ 承诺与实到之间**没有契约**'
                '（实到由后端自己的默认值决定）')
    # ⚠⚠⚠ **归位纪律（§5.72）在判定层也要有一道** ——
    #   「实到」必须是在**端点所属的那台机器**上量的
    #   ⇒ 远端端点的实到**必须在对机测** ⇒ 本机量到的**一律不算**。
    #   ⚠ 这条**不能只靠远端脚本自觉** ⇒ 判定层自己再挡一次。
    if item.get('measured_on_this_host') is False:
        return ('UNDECIDABLE', item.get('detail_hint')
                or '实到是在**别的机器**上量的 ⇒ 不可判（§5.72 归位纪律）')
    if promise is None:
        return ('UNDECIDABLE', item.get('detail_hint')
                or '承诺算不出来 ⇒ 不可判')
    if actual is None:
        return ('UNDECIDABLE', item.get('detail_hint')
                or '实到读不到 ⇒ 不可判（读不到 ≠ 没问题）')
    if promise == actual:
        return ('MATCH', '承诺 = 实到 = %d' % promise)
    if promise > actual:
        return ('PROMISE_OVER',
                '⚠ 承诺 %d **大于**实到 %d ⇒ 请求可能被截断/超限' % (promise, actual))
    return ('PROMISE_UNDER',
            '承诺 %d **小于**实到 %d ⇒ 能力被压低了' % (promise, actual))


def summarize_context_promise(data):
    """上下文承诺层 → 判定（§5.73，**纯函数**）。

    ⚠ **「没判过」必须写成「没判过」**（推广规则第一百六十二版）——
      `UNDECIDABLE` 与 `NOT_CONTROLLABLE` **是两个不同的数**：
      前者是「没读到」，后者是「判了，而且判出没有契约」。
    """
    if not isinstance(data, dict) or data.get('state') != 'READ':
        return {'state': (data or {}).get('state', 'UNKNOWN'),
                'detail': (data or {}).get('detail', '读不到'),
                'total': 0, 'matched': 0, 'promise_over': 0, 'promise_under': 0,
                'not_controllable': 0, 'undecidable': 0, 'items': [],
                'guard_accounts_for_context': None, 'verdict': 'UNDECIDED'}
    items = data.get('placements') or []
    counts = {'MATCH': 0, 'PROMISE_OVER': 0, 'PROMISE_UNDER': 0,
              'NOT_CONTROLLABLE': 0, 'UNDECIDABLE': 0}
    # ⚠ **判定在父进程做**（远端只采集事实）—— 与本探针其他层同一个分工。
    for it in items:
        verdict, detail = judge_context(it)
        it['verdict'] = verdict
        it['detail'] = detail
        if verdict in counts:
            counts[verdict] += 1
    guard = data.get('guard') or {}
    out = {
        'state': 'READ',
        'total': len(items),
        'matched': counts['MATCH'],
        'promise_over': counts['PROMISE_OVER'],
        'promise_under': counts['PROMISE_UNDER'],
        'not_controllable': counts['NOT_CONTROLLABLE'],
        'undecidable': counts['UNDECIDABLE'],
        'default_context_limit': data.get('default_context_limit'),
        'algorithm': data.get('algorithm'),
        'algorithm_source': data.get('algorithm_source'),
        'adapters': {k: {'state': v.get('state'),
                          'client_controls_context': v.get('client_controls_context'),
                          'evidence': v.get('evidence')}
                     for k, v in (data.get('adapters') or {}).items()},
        'guard_accounts_for_context': guard.get('accounts_for_context'),
        'guard_evidence': guard.get('evidence'),
        'ollama_server_default': data.get('ollama_server_default'),
        # ⚠⚠⚠ **§5.74**：有多少条落点的「服务器默认窗口」是**反事实** ——
        #   客户端已显式下发 num_ctx ⇒ 那个数**不会被使用** ⇒ 拿它当实到就是假红。
        'counterfactual': sum(1 for it in items
                              if it.get('counterfactual_default') is not None),
        'items': items,
    }
    if out['not_controllable']:
        out['verdict'] = 'NOT_CONTROLLABLE'
        out['detail'] = ('⚠ **%d 条落点的客户端控制不了上下文** ⇒ 承诺与实到没有契约'
                         % out['not_controllable'])
    elif out['promise_over']:
        out['verdict'] = 'PROMISE_OVER'
        out['detail'] = ('⚠ **%d 条「承诺 > 实到」** ⇒ 请求可能被截断/超限'
                         % out['promise_over'])
    elif out['promise_under']:
        out['verdict'] = 'PROMISE_UNDER'
        out['detail'] = ('**%d 条「承诺 < 实到」** ⇒ 能力被压低了' % out['promise_under'])
    elif out['matched'] and not out['undecidable']:
        out['verdict'] = 'MATCH'
        out['detail'] = '**全部可判的落点：承诺 = 实到**'
    else:
        out['verdict'] = 'UNDECIDABLE'
        out['detail'] = '实到读不到 ⇒ **不可判**（读不到 ≠ 没问题）'
        if out['counterfactual']:
            out['detail'] += ('；⚠ **%d 条落点的「服务器默认窗口」是反事实**'
                              '（客户端已显式下发 num_ctx ⇒ 那个数不会被使用）'
                              '⇒ **不是实到**' % out['counterfactual'])
    return out


def probe_context(config_path=None, ssh_alias=None, timeout=120):
    """在**读到路由表的那台机器**上跑上下文承诺层（§5.73）。

    ⚠ **归位**（§5.72）：回环端点必须在「读到路由表的那台机器」上测
    ⇒ 本机路由表 ⇒ 本机跑；对机路由表 ⇒ 经对机 SSH 跑。
    """
    import subprocess
    cfg = config_path or os.path.expanduser('~/.config/omlxc/config.toml')
    site_glob = ('~/.local/share/uv/tools/omlxc/lib/*/site-packages')
    script = CONTEXT_SCRIPT
    if ssh_alias:
        cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
               ssh_alias, pick_remote_python(ssh_alias), '-',
               cfg, site_glob, '15']
    else:
        cmd = [pick_local_python(), '-', cfg, site_glob, '15']
    try:
        proc = _br.run_compat(cmd, input=script, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return {'state': 'ERROR', 'detail': '跑不动：%s' % type(exc).__name__,
                'placements': []}
    out = (proc.stdout or '').strip()
    if proc.returncode != 0 or not out:
        return {'state': 'ERROR', 'detail': (proc.stderr or '').strip()[:200] or '无输出',
                'placements': []}
    try:
        return json.loads(out.splitlines()[-1])
    except ValueError as exc:
        return {'state': 'ERROR', 'detail': '解析失败: %s' % exc, 'placements': []}


# ── 第 11 层：权重存储依赖层（§5.78）────────────────────────────────
#
# ⚠⚠⚠ **为什么必须有这一层（§5.77 实测，MBP）**：
#   29 小时那次本地算力全灭，**触发条件之一是外置卷 `/Volumes/Model` 卡死**。
#   ⚠ **而实测发现：oMLX App 的 12 个模型（含主力 `mythos-fast`）的权重软链
#   **全部指向 `/Volumes/Model/LMStudio/**`** ⇒ ⇒ **整个本地对话能力挂在一个外置盘上**
#   ⇒ ⇒ 而**没有任何一层在核这件事**（§5.77：探针只判「后端 kind」，不判「权重在哪个卷」）。
#   ⇒ ⇒ 这一层回答三个问题：
#     ① **权重在哪个卷上** ② **那个卷现在通不通** ③ **只有一个落点的模型是不是也在那个卷上**
#     （**单点故障**：它一挂，那个模型 100% 不可用 ⇒ 整个本地对话能力塌掉）
#
# ⚠ **只读边界**：`settings.json`（**只取白名单字段**）· 目录列举（**带硬超时**）·
#   符号链接（**只 `readlink`，不碰目标文件系统**）· **不写任何文件**。
#
# ⚠⚠⚠ **「超时本身就是读数」**（§5.43 实测）：
#   外置卷卡死时，`stat` / `df` **正常**，但 **`ls` 最顶层就挂**（8s 硬超时被杀）
#   ⇒ ⇒ **判据必须是「能不能列出那个卷」**，不是「能不能 stat 到它」
#   ⇒ ⇒ **超时报 `UNREADABLE`（卷挂了），不是「不可判」** ——
#       **「测不出来」与「测不动」是两件事**（§5.60）。
#
# ⚠⚠⚠⚠⚠⚠⚠⚠⚠⚠ **部署漂移探针的【唯一实现】**（§5.80 第 13 面）
#
#   ⚠ **为什么单独抽成常量**（不是把逻辑留在远端脚本里）：
#     ① **远端脚本必须自包含**（它要能被 `ssh host python -` 整段送过去）
#     ② **但判据必须能在本机跑真代码**（§5.79 病 ②：测试自己抄一份 ⇒ 测的不是生产那份）
#     ⇒ ⇒ **一份字节，两个去处**：拼进远端脚本（`__DEPLOY_BLOCK__`）＋ 被测试直接 `exec`
#     ⇒ ⇒ ⇒ **不可能再分叉**（分叉 ⇒ 一处改了另一处没改 ⇒ 假绿）
#
#   ⚠⚠⚠ **三条铁律**（本波踩出来的）：
#     ① **三态不许混**（§5.60）：`READ`（读到了）/ `NO_INSTALL`（这台机上压根没装）/
#        `UNDECIDED`（没给清单或没给根）⇒ **「没有这一版」≠「这台机没这个东西」**
#     ② **路径里的 Python 版本不许写死** ⇒ **自己在 `lib/` 下找 `python*`**
#     ③ **「读不到」不许报成「特征不在」** ⇒ **尺子坏了，不是东西坏了**（推广规则 208）
DEPLOY_PROBE_BLOCK = r'''
def _probe_deploy_features(DEPLOY_ROOT, DEPLOY_FEATURES):
    """⚠⚠⚠ **已装运行时的特征在不在**（§5.80 第 13 面）—— **只读**。

    ⚠⚠⚠ **返回三态**（§5.60）：
      · `READ`       —— 已装包根在，特征逐条读出来了
      · `NO_INSTALL` —— 这台机上压根没有已装的 omlxc（**CI runner 常态**）
      · `UNDECIDED`  —— 没给清单 / 没给根 ⇒ **不可判**

    :param DEPLOY_ROOT: 已装包根（**可以带 `~`** ⇒ 这里自己展开）
    :param DEPLOY_FEATURES: 特征清单（**只解前三个**：名 / 相对路径 / 必须出现的字面量）
    :returns: ``{'state', 'features', 'root'}``
    """
    import glob
    import os
    import re

    # ⚠⚠⚠ **路径自己展开** —— `~` **不会**被远端 shell 展开（§5.79 踩过：
    #   路径填进脚本体时，`~` 必须由**脚本自己** `os.path.expanduser` 展开
    #   ⇒ ⇒ 否则「读不到」会被误报成「特征不在」⇒ ⇒ **尺子坏了，不是东西坏了**）
    DEPLOY_ROOT = os.path.expanduser(DEPLOY_ROOT or "")
    out = {"state": "UNDECIDED", "features": {}}
    if not DEPLOY_ROOT or not DEPLOY_FEATURES:
        return out

    def _py_ver_key(path):
        """⚠⚠⚠ **按版本号排序，不许按字典序** ——
        ⚠ 字典序里 `python3.9` **大于** `python3.14`（`'9' > '1'`）
        ⇒ ⇒ 挑错 ⇒ 读到旧的那份 ⇒ ⇒ **假红**。
        """
        _m = re.search(r"(\d+)(?:\.(\d+))?", os.path.basename(path))
        if not _m:
            return (0, 0, os.path.basename(path))
        return (int(_m.group(1)), int(_m.group(2) or 0), os.path.basename(path))

    # ⚠⚠⚠⚠⚠⚠ **⚠ 路径里的 python 版本【不许写死】** ——
    #   ⚠ **宿主若把 `.../uv/tools/omlxc/lib/python3.13/site-packages/omlxc` 写死**
    #   ⇒ ⇒ **uv 一换 Python 版本（3.13 → 3.14）⇒ 路径就不对了**
    #   ⇒ ⇒ **探针会报「全缺」⇒ 假红** ⇒ ⇒ **而真机上其实一切正常**
    #   ⇒ ⇒ **这是「清单会腐」的同族**（§5.80：清单没更新 ＝ 假绿）
    #   ⇒ ⇒ ✅ **自己探测**：向上找那个**装着 `python*` 的目录** ⇒ **版本变了也不用改探针**
    #
    # ⚠⚠⚠⚠⚠⚠⚠⚠⚠ **「向上找」而不是「固定退两层」** ——
    #   ⚠ 布局是 `<lib>/python3.X/site-packages/omlxc` ⇒ **`lib` 是 `python3.X` 的父目录**
    #   ⚠ **只退两层会退到 `python3.X` 自己** ⇒ ⇒ **glob 永远找不到**
    #   ⇒ ⇒ ⇒ **于是「动态探测」实际上一直是死代码**（真机上靠「回落原路径」蒙对）
    #   ⇒ ⇒ ⇒ **本波踩到**：字符串判据全绿、真机上却从没生效过 ⇒ ⇒ **行为判据才抓得住**
    _root = DEPLOY_ROOT
    if _root and "python3." in _root:
        _lib = os.path.dirname(_root)
        _cands = []
        for _hop in range(5):
            if not _lib:
                break
            try:
                _hits = [c for c in sorted(glob.glob(os.path.join(_lib, "python*")))
                         if os.path.isdir(c)]
            except Exception:
                _hits = []
            if _hits:
                _cands = _hits
                break
            _lib = os.path.dirname(_lib)
        if _cands:
            # ⚠⚠⚠ **挑【最新】的那个，而且只挑【真的装着这个包】的那个** ——
            #   ⚠ 挑错 ⇒ 读到旧版本的那份 ⇒ ⇒ **假红**
            #   ⚠ 挑到一个没装这个包的目录 ⇒ 同样落到「读不到」⇒ ⇒ **尺子坏了**
            _cands.sort(key=_py_ver_key)
            for _c in reversed(_cands):
                _try = os.path.join(_c, "site-packages", "omlxc")
                if os.path.isdir(_try):
                    _root = _try
                    break
    if not _root or not os.path.isdir(_root):
        # ⚠⚠⚠⚠⚠ **「已装包根不存在」⇒ 整条【不可判】，不是「全缺」** ——
        #   ⚠ **CI runner 上根本没有 omlxc** ⇒ ⇒ 那不是「这一版没部署」，
        #   ⇒ ⇒ **那是「这台机上压根没这个东西」** ⇒ ⇒ **报「全缺」＝ 假红**
        #   ⇒ ⇒ **两种「不在」必须分开**（§5.60 同源：读不到 ≠ 0 ≠ 不在）
        out["state"] = "NO_INSTALL"
        out["root"] = _root or DEPLOY_ROOT
        return out
    out["state"] = "READ"
    out["root"] = _root
    # ⚠⚠⚠ **只解前三个**（名 / 相对路径 / 必须出现的字面量）——
    #   第四个是**给人看的说明**，**不进脚本**（远端脚本里没必要带）
    for _feat in DEPLOY_FEATURES:
        _name, _rel, _needle = _feat[0], _feat[1], _feat[2]
        _rec = {"state": "UNDECIDED"}
        _path = os.path.join(_root, _rel)
        try:
            if not os.path.exists(_path):
                _rec["state"] = "MISSING"
            else:
                with open(_path, "r", errors="replace") as _fh:
                    _txt = _fh.read(4 * 1024 * 1024)
                _rec["state"] = "READ"
                _rec["found"] = (not _needle) or (_needle in _txt)
        except FileNotFoundError:
            _rec["state"] = "MISSING"
        except Exception as exc:
            _rec["state"] = "UNDECIDED"
            _rec["error"] = type(exc).__name__
        out["features"][_name] = _rec
    return out
'''


# ⚠⚠⚠⚠⚠⚠ **远端脚本的占位符名单**（§5.80 第 13 面补）
#   ⚠⚠⚠ **名单与模板必须【同步】** —— 新加一个占位符而忘了加进这份名单
#   ⇒ ⇒ **漏替换不会被发现** ⇒ ⇒ 远端 `NameError` ⇒ ⇒ **整层静默死掉**
#   ⇒ ⇒ ⚠ **这正是「清单会腐」的同族**（§5.80：清单没更新 ＝ 假绿）
#   ⇒ ⇒ ✅ **有合同测试把「模板里实际出现的占位符」与「这份名单」对账**
#   ⇒ ⇒ ⇒ **名单腐了会被当场抓住**（而不是等到某台机静默少一层读数）
SCRIPT_PLACEHOLDERS = (
    '__ROOTS__', '__FARM__', '__VOLINFO__', '__FSCK_LOG__',
    '__DEPLOY_ROOT__', '__DEPLOY_FEATURES__', '__DEPLOY_BLOCK__',
)
STORAGE_SCRIPT = r'''
"""§5.78 第 11 层：权重存储依赖层 —— **只读**。

只读边界：App 的 `settings.json`（**只取白名单字段**）· 目录列举（**带硬超时**）·
符号链接（**只 readlink**，不碰目标文件系统）· **不写任何文件**。
"""
import glob
import json
import os
import subprocess
import sys
import time

TIMEOUT = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0


def _run_bounded(argv, timeout):
    """跑一个子进程，**到点就杀，杀完不回收**。

    ⚠⚠⚥⚠▣ **⚠ 这里原本是 `subprocess.run(..., timeout=)`** ——
      ⚠ **POSIX 上它在超时后调 `process.wait()`（无限等）**
      ⇒ ⇒ ⚠ **子进程卡在【不可中断】的 I/O 里时，父进程跟着一起挂死**
      ⇒ ⇒ ⚠ **实测（2026-10-27 · MBP）：`/Volumes/Model` 的 readdir 就是这种**
      ⇒ ⇒ ⚠ **⇒ 远端脚本自己挂死** ⇒ ⇒ ⚠ **⇒ SSH 调用一直等到 120 秒上限**
      ⇒ ⇒ ✅ **⇒ 改成【轮询 + 到点就杀 + 杀完不回收】**
        （⚠ **杀完不回收**是故意的：⚠ **它可能收不回来** ⇒ ⇒ **等它就是再挂一次**）

    ⚠ **⚠ 这是一份【第二实现】**（⚠ 仓里的 `scripts/_bounded_read.py` 是第一份）
      ⇒ ⇒ ⚠ **⚠ 为什么不能直接用它**：⚠ **远端脚本必须自包含**
      （⚠ 它跑在对机上 ⇒ ⚠ **那个仓不一定存在**）⇒ ⇒ ⚠ **只能自带**
      ⇒ ⇒ ⚠ **两份实现不许分叉** ⇒ ⇒ ⚠ **判据必须【两个都钉住】**
    """
    try:
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
    except Exception:
        return None, None
    deadline = time.time() + timeout
    while True:
        try:
            # ⚠⚠⚥ **⚠ 轮询间隔不许比【预算】粗** ——
            #   ⚠ **粗过预算 ⇒ 那个预算形同虚设**（⚠ 实测：`timeout=0.001`
            #   ⚠ **却用了 0.2 秒的轮询** ⇒ ⇒ **子进程早跑完了还在等**）
            _wait = max(0.0005, min(0.2, deadline - time.time()))
            out, err = proc.communicate(timeout=_wait)
            return out, err
        except subprocess.TimeoutExpired:
            if time.time() >= deadline:
                try:
                    proc.kill()
                except Exception:
                    pass
                try:
                    proc.wait(timeout=0.5)
                except Exception:
                    pass
                return None, None
# ⚠⚠⚠ **必须自己展开 `~`**（§5.78 实测踩到）：
#   远端走 `ssh host python - <args>` ⇒ **远端 shell 会把 `~` 展开**
#   ⇒ 而本地走 `[python, '-', <args>]` ⇒ **没有 shell ⇒ `~` 不展开**
#   ⇒ ⇒ **同一个脚本，两条路径读的不是同一个文件**
#   ⇒ ⇒ **本机那条恒为「不可判」** —— 这是**尺子坏了**，不是「那台机没模型」
#   ⇒ ⇒ **展开必须在脚本里做**（不依赖 shell 的隐式行为 —— §5.41 的老毛病）。
SETTINGS = os.path.expanduser(sys.argv[1])
# ⚠⚠⚠ **子进程用哪个解释器，由宿主指定**（argv[3]）——
#   ⚠ **不许从 `sys` 里取解释器路径**：`tests/test_portability_contract.py` 有既有合同
#   「本机脚本执行不许直接用当前解释器」⇒ ⇒ 那就是「在 3.9 上跑探针 ⇒
#   整层静默死掉」那条缝（§5.52）。
#   ⇒ ⇒ 宿主传**它自己挑出来的那个**（`pick_local_python()` / `pick_remote_python()`）
#   ⇒ ⇒ 实在没传 ⇒ 退回 `python3`（子程序只用 `os.scandir` + `json` ⇒ 3.9 也够）。
PY = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else "python3"
# ⚠⚠⚠ **卷根由宿主填进脚本体** —— 「这个模型在哪个卷上」是**事实**（哪个挂载点），
#   **不是**「路径看起来像不像外置盘」的启发式。
#   ⇒ ⇒ 宿主把它实测到的**已挂载卷**列表填进来 ⇒ ⇒ 脚本按**最长前缀**归组。
#   ⇒ ⇒ **这样判据就可以被测试**（填一个假的卷根进去即可）。
#   ⚠⚠⚠ **不能把它当命令行参数传** —— `python3 -` 的 stdin 是程序本身，
#   而远端 **zsh 会把 `[...]` 当 glob 展开**（实测 `bad pattern`，§5.43 同一个坑）。
ROOTS = __ROOTS__
# ⚠⚠⚠ **仓库那份软链农场**（`models-active/`）也要读 ——
#   `bin/omlx app sync --apply` 是**从它**投影出 `app-models/` 的
#   ⇒ ⇒ 所以它才是「**下一次物化会把什么带进 App 的清单**」的答案
#   ⇒ ⇒ **App 现在那份是好的，不代表下一次物化还是好的**（§5.78 实测：
#   仓里 30 条软链有 21 条断链，而 App 那份 11 条全好）。
FARM = __FARM__
# ⚠⚠⚠ **卷的身份**（UUID / 卷名 / 介质 / 协议 / 是否外置）由宿主用
#   `diskutil info`（**只读**）实测后填进来 —— ⚠ **不能靠路径猜**
#   ⇒ ⇒ 「同名不等于同物」：`/Volumes/Model` 在两台机上就是两块不同的盘。
VOLINFO = __VOLINFO__
# ⚠⚠⚠ **取证痕迹**（§5.79）：macOS 的 `fsck_apfs` 记录**哪个卷被判过不干净**
#   ⇒ ⇒ **「这盘坏过没有」从此有机器可读的答案**
#   ⚠⚠⚠ **判据必须按卷 UUID** —— ⚠ **`/dev/rdiskN` 会漂**
#   （实测：同一个 `rdisk7s1` 在 10-04 是卷 `Model`、10-06 是卷 `Lex`）
#   ⇒ ⇒ **按编号归属 = 按「当时的编号」归属 = 随机归属**。
FSCK_LOG = __FSCK_LOG__
# ⚠⚠⚠ **部署漂移**（§5.80 第 13 面）：**已装包根** ＋ **特征清单**
#   ⇒ ⇒ **由宿主填进来**（路径填脚本体 —— §5.43 那个坑：带空格会被远端 shell 拆开）
#   ⇒ ⇒ **清单在宿主侧**（本仓声明 ⇒ CI hermetic ⇒ 上游合了新 PR 就加一行）
# ⚠⚠⚠⚠⚠ **路径展开与「Python 版本探测」不许散在脚本层** ——
#   ⇒ ⇒ **它们是同一件事的两半**（先把 `~` 展开，再在 `lib/` 下找 `python*`）
#   ⇒ ⇒ **必须由下面那个函数一起做**（`DEPLOY_PROBE_BLOCK` ⇒ 唯一实现）
#   ⇒ ⇒ ⚠ **拆开写 ⇒ 就有了「一处改了另一处没改」的缝**（§5.79 病 ① 的同族）
#   ⇒ ⇒ ⚠ `~` **不会**被远端 shell 展开（§5.79 踩过 ⇒ 「读不到」会被误报成
#   ⇒ ⇒   ⇒ 「特征不在」⇒ ⇒ **尺子坏了，不是东西坏了**）
DEPLOY_ROOT = __DEPLOY_ROOT__
DEPLOY_FEATURES = __DEPLOY_FEATURES__

# ⚠ 子进程只做一件事：**列一个目录**。**超时 = 那个目录读不动** ⇒ 杀掉它。
# ⚠⚠⚠ **子进程必须报出「为什么读不到」**（§5.78 实测，MBP）：
#   `FileNotFoundError`（**目录根本不存在**）与「超时（卷挂了）」是**两件事**：
#   · 前者 ⇒ **目标必然不存在 ⇒ 可判定为断链**
#   · 后者 ⇒ **不可判**（「测不出来」≠「测不动」，§5.60）
#   ⇒ ⇒ **混在一起 ⇒ 断链数被少报**：实测 MBP 农场 30 条软链里
#   **8 条的目标父目录不存在** ⇒ 当成「不可判」⇒ 断链报 **11**，
#   真值 **20** ⇒ ⇒ **一个「不可判」吃掉了 9 条本可判定的事实**。
_CHILD = (
    "import os,sys,json\n"
    "try:\n"
    "    names=[]\n"
    "    with os.scandir(sys.argv[1]) as it:\n"
    "        for e in it:\n"
    "            names.append(e.name)\n"
    "            if len(names)>=500: break\n"
    "    print(json.dumps({'ok': True, 'names': names}))\n"
    "except Exception as exc:\n"
    "    print(json.dumps({'ok': False, 'err': type(exc).__name__}))\n"
)

# ⚠⚠⚠ **「这个模型在不在」必须在**同一个带硬超时的子进程**里判** ——
#   `os.path.exists()` 会去 stat 目标 ⇒ **目标所在的卷挂着时它会挂住**
#   ⇒ ⇒ 「列那个目录，看有没有这个名字」是**唯一安全**的判法（§5.43 的形态）。

out = {
    "state": "READ",
    "model_root": None,
    "model_root_state": None,
    "models": [],
    "volumes": {},
    "errors": [],
}


def err(msg):
    if len(out["errors"]) < 20:
        out["errors"].append(str(msg)[:200])


def list_dir(root, timeout):
    """列一个目录。⇒ ('READ', names) / ('MISSING', why) / ('UNREADABLE', None)
                      / ('UNDECIDED', why)

    ⚠⚠⚠ **四种状态不许混**（§5.60：「测不出来」≠「测不动」≠「不在」）：
      · `READ`       —— 列得出来
      · `MISSING`    —— **目录不存在** ⇒ **可判定为「不在」**
      · `UNREADABLE` —— **超时** ⇒ **那个卷挂着**（§5.43 的形态）
      · `UNDECIDED`  —— **读不到但不知道为什么**（权限 / 解析失败 / 别的错）
    ⚠⚠ **超时不是「不可判」** —— §5.43 实测：卡死的卷上 `stat`/`df` 正常、
      但 `ls` 挂死 ⇒ ⇒ **列不出来 = 那个卷读不动** ⇒ 报 `UNREADABLE`。
    """
    # ⚠⚠⚥⚠▣ **⚠ 改用有界运行器**（⚠ `subprocess.run(timeout=)` 会把父进程一起挂死）
    out_s, err_s = _run_bounded([PY, "-c", _CHILD, root], timeout)
    if out_s is None:
        # ⚠ **超时 = 那个卷读不动**（§5.43 的形态）⇒ ⇒ **可判定的事实**
        return "UNREADABLE", None
    try:
        payload = json.loads((out_s or "").strip().splitlines()[-1])
    except Exception:
        return "UNDECIDED", "parse"
    if isinstance(payload, dict) and payload.get("ok"):
        return "READ", payload.get("names") or []
    _err = payload.get("err") if isinstance(payload, dict) else None
    if _err in ("FileNotFoundError", "NotADirectoryError"):
        # ⚠⚠⚠ **「目标必然不存在」** —— 某个路径分量不存在 / 不是目录
        #   ⇒ ⇒ 目标**不可能存在** ⇒ ⇒ **可判定为断链**（不是「不可判」）。
        return "MISSING", _err
    return "UNDECIDED", _err or "unknown"


def resolve_chain(path, safe_root, max_hops=8):
    """沿软链链走到底 —— **只 `readlink`，绝不 stat 目标**。

    ⚠⚠⚠ **为什么必须解链**（§5.78 实测，MBP）：
      农场里有 `reasoning/current -> mythos-fast -> /Volumes/Model/...` 这种
      **两跳**的链 ⇒ ⇒ **只解一跳会把「断链」漏判成好链**
      ⇒ ⇒ 实测：只解一跳 ⇒ 19 条断链；解链 ⇒ **20 条**
      （与 `os.path.exists` 的真值逐条一致）。
    ⚠⚠⚠ **安全边界**：**只在 `safe_root` 之内继续解链** ——
      农场与 `app-models` 都在**系统盘**上 ⇒ ⇒ `readlink` 它们**不会碰到外置卷**
      ⇒ ⇒ **卡死的卷不会把这一层挂住**（§5.43 的形态）。
      下一跳一旦跑到 `safe_root` 之外 ⇒ ⇒ 那就是终点（**不再 readlink 外置卷上的东西**）。
    """
    cur = path
    root = os.path.abspath(safe_root)
    for _ in range(max_hops):
        try:
            nxt = os.readlink(cur)
        except OSError:
            return cur
        nxt_abs = nxt if os.path.isabs(nxt) else os.path.join(os.path.dirname(cur), nxt)
        nxt_abs = os.path.abspath(nxt_abs)
        if not (nxt_abs == root or nxt_abs.startswith(root + os.sep)):
            return nxt_abs
        cur = nxt_abs
    return cur


def volume_root_of(path):
    """路径落在哪个卷上。

    ⚠ **按宿主传进来的已挂载卷做最长前缀匹配** ⇒ ⇒ 这是**事实**。
    ⚠ 都不匹配 ⇒ 归 `host`（**不随任何外置卷走**）。
    """
    best = "host"
    for root in ROOTS:
        if path == root or path.startswith(root.rstrip(os.sep) + os.sep):
            if len(root) > len(best):
                best = root
    return best


# ① App 的模型根（**白名单**：只取 `model.model_dir`，绝不打印密钥那块）
try:
    with open(SETTINGS, "r", encoding="utf-8", errors="replace") as fh:
        _settings = json.load(fh)
    _model = _settings.get("model") or {}
    _root = _model.get("model_dir")
    out["model_root"] = _root if isinstance(_root, str) and _root else None
except Exception as exc:
    out["state"] = "UNDECIDED"
    out["detail"] = ("读不到 %s ⇒ 权重存储**不可判**（读不到 ≠ 没有）"
                     % SETTINGS)
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)

if not out["model_root"]:
    out["state"] = "UNDECIDED"
    out["detail"] = "%s 里没有 `model.model_dir` ⇒ 权重存储**不可判**" % SETTINGS
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)

# ② 列举模型根（**带硬超时** ⇒ 模型根本身也可能挂）
_root_state, _names = list_dir(out["model_root"], TIMEOUT)
out["model_root_state"] = _root_state
if _root_state == "MISSING":
    # ⚠⚠⚠ **模型根不存在是「可判定的事实」**，不是「不可判」
    #   ⇒ ⇒ 留给汇总层判红（**权重不在那儿 ⇒ App 一个模型都加载不了**）。
    out["detail"] = ("模型根 %s **不存在** ⇒ ⇒ **权重不在那儿**"
                     " ⇒ ⇒ **App 一个模型都加载不了**" % out["model_root"])
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)
if _root_state != "READ":
    out["detail"] = ("模型根列不出来（%s）⇒ **权重存储不可判**"
                     % ("超时 ⇒ 那个卷可能挂着" if _root_state == "UNREADABLE"
                        else _root_state))
    print(json.dumps(out, ensure_ascii=False))
    sys.exit(0)

# ③ 每条软链：**只 `readlink`**（不 stat 目标 ⇒ **目标挂着也不会卡住这里**）
_volumes = {}
for _name in _names or []:
    # ⚠ **隐藏文件不是模型** —— `app-models/.omlxc-managed.json` 是**清单**，
    #   把它算成「一个模型」会把外置卷上的模型数报多一个（假数）。
    if _name.startswith("."):
        continue
    _entry = os.path.join(out["model_root"], _name)
    # ⚠⚠⚠ **解链**（§5.78）：只看一跳会把「两跳链」判错 ⇒ ⇒
    #   **卷归属**必须按**最终目标**算（`app-models/x -> y -> /Volumes/Model/...`）。
    _physical = resolve_chain(_entry, out["model_root"])
    _volume = volume_root_of(_physical)
    _volumes.setdefault(_volume, []).append(_name)
    out["models"].append({"name": _name, "physical": _physical,
                          "volume": _volume, "resolves": None})

# ③-2 **投影 vs 实物**：每个模型的**目标是不是真的在**（**带硬超时**）
#   ⚠ **判法只能是「列那个目录，看有没有这个名字」** —— `exists()` 会 stat 目标，
#   而**目标所在的卷挂着时 stat 也会卡** ⇒ ⇒ 必须复用上面那个带硬超时的子进程。
#   ⚠ **按目标父目录归组** ⇒ ⇒ 同一个卷上的十几个模型只列几次。
_parents = {}
for _m in out["models"]:
    _parent = os.path.dirname(_m["physical"])
    _parents.setdefault(_parent, []).append(_m["name"])
for _parent, _names_in in _parents.items():
    _state, _listing = list_dir(_parent, TIMEOUT)
    if _state == "READ":
        _set = set(_listing or [])
        for _m in out["models"]:
            if _m["name"] in _names_in:
                _m["resolves"] = os.path.basename(_m["physical"]) in _set
                _m["resolve_state"] = "READ"
    elif _state == "MISSING":
        # ⚠⚠⚠ **父目录不存在 ⇒ 目标必然不存在** ⇒ **可判定为断链**
        #   ⇒ ⇒ 不许当成「不可判」（§5.60：「测不出来」≠「测不动」≠「不在」）。
        for _m in out["models"]:
            if _m["name"] in _names_in:
                _m["resolves"] = False
                _m["resolve_state"] = "MISSING"
    else:
        # ⇒ 列不出来（超时 / 别的错）⇒ **不可判**（不是「不在」）
        for _m in out["models"]:
            if _m["name"] in _names_in:
                _m["resolves"] = None
                _m["resolve_state"] = _state

# ④ 每个卷现在通不通（**带硬超时** ⇒ 超时 = 读不动）
for _volume, _members in _volumes.items():
    if _volume == "host":
        out["volumes"][_volume] = {"models": len(_members), "readable": "READ",
                                   "members": sorted(_members)}
        continue
    _state, _why = list_dir(_volume, TIMEOUT)
    out["volumes"][_volume] = {"models": len(_members), "readable": _state,
                               "members": sorted(_members)}
    # ⚠⚠⚠ **卷的身份**（宿主用 `diskutil info` 实测后填进来的）
    out["volumes"][_volume]["identity"] = VOLINFO.get(_volume) or {}

# ④' **全部外置卷的身份**（不只「上面摆着权重的那些」）——
#   ⇒ ⇒ **健康与取证痕迹要报全部外置卷**（否则「那块盘坏过没有」没人看见）
out["volume_identity_all"] = {p: (VOLINFO.get(p) or {}) for p in VOLINFO}

# ④' **取证痕迹**（§5.79）：`fsck_apfs` 判过哪个卷不干净
#   ⚠⚠⚠ **这里只把原始行带回去** ⇒ ⇒ **归属与判读在宿主侧做**
#   ⇒ ⇒ **判读逻辑是纯函数** ⇒ ⇒ **能被测试**（§5.44 同一个教训：
#   远端脚本里的逻辑不真跑就测不到）。
out["fsck"] = {"path": FSCK_LOG, "state": "UNDECIDED", "lines": []}
if FSCK_LOG:
    try:
        with open(FSCK_LOG, "r", errors="replace") as _fh:
            _raw = _fh.read(4 * 1024 * 1024)
        _lines = [ln for ln in _raw.splitlines() if "uuid=" in ln]
        out["fsck"]["state"] = "READ"
        out["fsck"]["lines"] = _lines[-400:]
    except FileNotFoundError:
        out["fsck"]["state"] = "MISSING"
    except Exception as exc:
        out["fsck"]["state"] = "UNDECIDED"
        out["fsck"]["error"] = type(exc).__name__

# ④-2 **部署漂移**（§5.80 第 13 面）：**已装运行时的特征在不在**
#   ⚠⚠⚠ **判据是「逐特征」，不是「拿单个文件 diff 定位整版」**（§5.80 ① 的教训）
#   ⇒ ⇒ 特征清单与已装包根**由宿主填进来**（路径填脚本体，不当参数传 —— §5.43 那个坑）
#   ⇒ ⇒ **判读在宿主侧做**（纯函数 ⇒ 可测）
#   ⚠ **只读**：只 open + 读，不写、不改。
#   ⚠⚠⚠⚠⚠⚠⚠ **实现只有一份** —— `DEPLOY_PROBE_BLOCK`（本仓常量）**既被拼进这个脚本**、
#   ⇒ ⇒ **又被合同测试直接执行**（同一份字节）
#   ⇒ ⇒ ⇒ **不存在「测试自己抄一份生产代码」**（§5.79 变异 F12/F13 逼出来的病 ②）
#   ⇒ ⇒ ⇒ **也不存在「测试跑的是那份、远端跑的是另一份」**（病 ③：判据要打在接线上）
__DEPLOY_BLOCK__
out["deploy_features"] = _probe_deploy_features(DEPLOY_ROOT, DEPLOY_FEATURES)

# ⑤ **仓库那份农场**（`models-active/`）——「下一次物化会把什么带上去」
out["repo_farm"] = {"path": FARM, "state": "UNDECIDED", "links": 0,
                    "broken": [], "unresolved": []}
if FARM:
    _fstate, _fnames = list_dir(FARM, TIMEOUT)
    out["repo_farm"]["state"] = _fstate
    if _fstate == "READ":
        _broken = []
        _unresolved = []
        _total = 0
        for _sub in _fnames or []:
            if _sub.startswith("."):
                continue
            _subpath = os.path.join(FARM, _sub)
            _sstate, _snames = list_dir(_subpath, TIMEOUT)
            if _sstate != "READ":
                continue
            for _leaf in _snames or []:
                if _leaf.startswith("."):
                    continue
                _leafpath = os.path.join(_subpath, _leaf)
                try:
                    os.readlink(_leafpath)
                except OSError:
                    continue
                _total += 1
                # ⚠⚠⚠ **解链**（§5.78 实测）：农场里有 **两跳**的链
                #   （`reasoning/current -> reasoning/mythos-fast -> /Volumes/Model/...`）
                #   ⇒ ⇒ 只解一跳 ⇒ **断链被漏判成好链**（实测 19 vs 真值 20）。
                _abs = resolve_chain(_leafpath, FARM)
                _pstate, _plist = list_dir(os.path.dirname(_abs), TIMEOUT)
                if _pstate == "READ":
                    if os.path.basename(_abs) not in set(_plist or []):
                        _broken.append("%s/%s" % (_sub, _leaf))
                elif _pstate == "MISSING":
                    # ⚠⚠⚠ **父目录不存在 ⇒ 目标必然不存在** ⇒ **可判定为断链**
                    _broken.append("%s/%s" % (_sub, _leaf))
                else:
                    # ⇒ 读不动（超时 / 别的错）⇒ **不可判**（不算断链，也不算好）
                    _unresolved.append("%s/%s" % (_sub, _leaf))
        out["repo_farm"]["links"] = _total
        out["repo_farm"]["broken"] = sorted(_broken)
        out["repo_farm"]["unresolved"] = sorted(_unresolved)

print(json.dumps(out, ensure_ascii=False))
'''


def bounded_listdir(path, timeout=8):
    """列一个目录，**带硬超时**（子进程 ⇒ 超时会被杀掉）。

    ⚠⚠⚠ **为什么必须是子进程**：卡死的卷上 `stat`/`df` **正常**，
    但 **`ls` 最顶层就挂**（§5.43 实测：8s 硬超时被杀）
    ⇒ ⇒ **在同一个进程里 `os.listdir` 会把整个探针挂住** ⇒ ⇒ 必须隔在子进程里。

    ⚠⚠⚠ **四种状态不许混**（§5.60：「测不出来」≠「测不动」≠「不在」）：
      · `READ`       —— 列得出来
      · `MISSING`    —— **目录不存在** ⇒ **可判定为「不在」**
      · `UNREADABLE` —— **超时** ⇒ **那个卷挂着**（§5.43 的形态）
      · `UNDECIDED`  —— **读不到但不知道为什么**（权限 / 解析失败 / 别的错）
    ⚠⚠ **口径必须与远端脚本的 `list_dir` 一致** —— 两处各写一份 ⇒ 必然漂移
      ⇒ ⇒ `TestStorageDependencyLayer` 里有一条**行为等价**测试盯着这件事。

    :returns: ``('READ', names)`` / ``('MISSING', why)`` / ``('UNREADABLE', None)``
              / ``('UNDECIDED', why)``
    """
    child = ("import os,sys,json\n"
             "try:\n"
             "    names=[]\n"
             "    with os.scandir(sys.argv[1]) as it:\n"
             "        for e in it:\n"
             "            names.append(e.name)\n"
             "            if len(names)>=500: break\n"
             "    print(json.dumps({'ok': True, 'names': names}))\n"
             "except Exception as exc:\n"
             "    print(json.dumps({'ok': False, 'err': type(exc).__name__}))\n")
    try:
        proc = _br.run_compat([pick_local_python(), '-c', child, path],
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 'UNREADABLE', None
    except Exception as exc:
        return 'UNDECIDED', type(exc).__name__
    try:
        payload = json.loads((proc.stdout or '').strip().splitlines()[-1])
    except Exception:
        return 'UNDECIDED', 'parse'
    if isinstance(payload, dict) and payload.get('ok'):
        return 'READ', payload.get('names') or []
    err = payload.get('err') if isinstance(payload, dict) else None
    if err in ('FileNotFoundError', 'NotADirectoryError'):
        # ⚠⚠⚠ **「目标必然不存在」** ⇒ **可判定为「不在」**
        return 'MISSING', err
    return 'UNDECIDED', err or 'unknown'


def candidate_volume_roots(timeout=8):
    """实测**已挂载的用户可见卷**（只读）—— `/Volumes` 下的那些。

    ⚠ **只列 `/Volumes` 本身**（它在系统盘上 ⇒ 列它不会挂）
    ⇒ ⇒ **挂死的卷不会让这一行失败** —— 它的「读不动」要由脚本里
    **带硬超时的列举**去报（§5.43 的形态）。
    ⚠ **列不出来 ⇒ 返回空列表**（⇒ 全部归 `host`）⇒ **不是「没有卷」**。
    """
    state, names = bounded_listdir('/Volumes', timeout)
    if state != 'READ':
        return []
    roots = []
    for name in names or []:
        if name.startswith('.'):
            continue
        p = os.path.join('/Volumes', name)
        try:
            # ⚠⚠⚠ **软链不是「另一个卷」**（§5.79 实测，mini）：
            #   `/Volumes/Macintosh HD` ⇒ **指向 `/` 的软链**（那是**启动卷的别名**）
            #   ⇒ ⇒ 把它当独立卷 ⇒ ⇒ **同一个盘被数成两个**
            #   ⇒ ⇒ 启动卷本来就归 `host` ⇒ ⇒ **软链一律跳过**。
            if not is_real_volume_entry(p):
                continue
            if os.path.isdir(p):
                roots.append(p)
        except OSError:
            continue
    return sorted(roots)


def summarize_storage_dependency(data, route=None):
    """权重存储依赖 → **单点故障判据**（§5.78，**纯函数** —— 便于单测钉住）。

    ⚠⚠⚠ **这一层回答的是「事故链里那一环」**：
      **卷挂 ⇒ 权重读不到 ⇒ 后端探测失败 ⇒ 后端判死 ⇒ 只有一条落点的模型 100% 不可用**
      ⇒ ⇒ 前面三环在 §5.77 查清了，**这一环从来没人核过**。

    ⚠ **四条口径不许混**（§5.60：「测不出来」≠「测不动」≠「不在」）：
      · `READ` —— **列得出来** ⇒ 那个卷现在读得动
      · `UNREADABLE` —— **列不动（超时）** ⇒ **那个卷现在挂了**（§5.43 的形态）
      · `MISSING` —— **那个东西根本不存在** ⇒ **可判定的事实**（不是「不可判」）
      · `UNDECIDED` —— **读不到/解析不了** ⇒ **不可判**（不是「挂了」）

    :param data: 远端脚本的输出
    :param route: 路由表（用来数「这个模型有几个落点」⇒ **单点故障**）
    :returns: ``{'state', 'detail', 'verdict', 'volumes', 'external_volumes',
      'models_on_external_volume', 'single_point_failures', 'unreadable_volumes',
      'missing_volumes', 'unresolved_models', 'repo_farm_broken'}``
    """
    if not isinstance(data, dict) or data.get('state') != 'READ':
        return {'state': (data or {}).get('state', 'UNKNOWN'),
                'detail': (data or {}).get('detail', '读不到'),
                'verdict': 'UNDECIDED', 'volumes': {},
                'external_volumes': [], 'models_on_external_volume': [],
                'single_point_failures': [], 'unreadable_volumes': [],
                'missing_volumes': [], 'unresolved_models': [],
                'repo_farm_broken': [], 'repo_farm_unresolved': [],
                'volume_identity': {}, 'volume_fsck': {}, 'volumes_dirty': [],
                'fsck_state': 'UNDECIDED', 'fsck_log': None, 'fsck_records': {},
                'models': []}
    volumes = data.get('volumes') or {}
    models = data.get('models') or []
    external = sorted(v for v in volumes if v and v != 'host')
    unreadable = sorted(v for v in external
                         if (volumes.get(v) or {}).get('readable') == 'UNREADABLE')
    # ⚠⚠⚠ **「卷不见了」与「卷读不动」是两条口径**（§5.60）
    #   ⇒ 但**两条都意味着「在那个卷上的权重读不到」** ⇒ ⇒ 都判红。
    missing = sorted(v for v in external
                     if (volumes.get(v) or {}).get('readable') == 'MISSING')
    on_external = sorted(m.get('name') for m in models
                          if m.get('volume') and m.get('volume') != 'host'
                          and m.get('name'))
    # ⚠ **单点故障**：**只有一个落点**的模型，其权重又在**外置卷**上
    #   ⇒ ⇒ **那个卷一挂，这个模型 100% 不可用** ⇒ ⇒ 整个本地对话能力塌掉。
    placement_count = {}
    for p in ((route or {}).get('placements_detail') or []):
        mid = p.get('model_id')
        if mid:
            placement_count[mid] = placement_count.get(mid, 0) + 1
    by_name = {m.get('name'): m for m in models if m.get('name')}
    single = []
    # ⚠⚠⚠ **「连不上名字」的那些必须单列** —— 这一格是**同名匹配**出来的
    #   ⇒ ⇒ **App 的模型名与路由表的 `model_id` 不是同一个命名空间**
    #   （实测 mini：App 里叫 `mythos` / `coding`，路由表里叫 `mythos-fast` / `coding-next`）
    #   ⇒ ⇒ **同名才算得出单点** ⇒ ⇒ **算不上的那些，单点状况**不可判**
    #   ⇒ ⇒ **不许把它们悄悄算成「不是单点」**（那会把上界说成实测值）。
    unmatched = []
    for name in on_external:
        m = by_name.get(name) or {}
        count = placement_count.get(name)
        if count is None:
            unmatched.append(name)
        elif count == 1:
            single.append({'model': name, 'volume': m.get('volume'),
                           'placements': count})
    out = dict(data)
    out['volumes'] = volumes
    out['external_volumes'] = external
    out['models_on_external_volume'] = on_external
    out['unreadable_volumes'] = unreadable
    out['missing_volumes'] = missing
    out['single_point_failures'] = sorted(single, key=lambda x: x['model'])
    out['unmatched_external_models'] = sorted(unmatched)
    # ⚠⚠⚠ **投影 vs 实物**（§5.78）：软链**指的地方现在到底有没有那个模型**
    #   ⇒ ⇒ 这是「仓库里的软链农场」与「盘上的实物」之间的那条缝
    #   ⇒ ⇒ **断链 = 投影过期** ⇒ ⇒ **下一次 `app sync --apply` 会把它物化进
    #   App 的清单** ⇒ ⇒ **App 的模型清单会少掉这些模型**（§5.78 实测）。
    unresolved = sorted(m.get('name') for m in models
                        if m.get('resolves') is False and m.get('name'))
    out['unresolved_models'] = unresolved
    # ⚠⚠⚠ **仓库那份农场**（`models-active/`）—— 「下一次物化会把什么带进 App 的清单」
    farm = data.get('repo_farm') or {}
    farm_broken = sorted(farm.get('broken') or [])
    # ⚠ **「不可判」必须单列**（§5.60）—— **不能混进断链数**，
    #   也不能混进好链数 ⇒ ⇒ 报告里两个数分开报。
    farm_unresolved = sorted(farm.get('unresolved') or [])
    farm_links = farm.get('links')
    out['repo_farm'] = farm
    out['repo_farm_broken'] = farm_broken
    out['repo_farm_unresolved'] = farm_unresolved
    out['repo_farm_links'] = farm_links
    # ⚠⚠⚠⚠ **取证痕迹**（§5.79）：**这个卷被判过不干净吗**
    #   ⚠⚠⚠ **判据按卷 UUID** —— ⚠ **`/dev/rdiskN` 会漂**（实测同一个
    #   `rdisk7s1` 在 10-04 是卷 `Model`、10-06 是卷 `Lex`）
    #   ⇒ ⇒ **按编号归属 = 随机归属**。
    fsck = data.get('fsck') or {}
    records = parse_fsck_records(fsck.get('lines') or [])
    out['fsck_state'] = fsck.get('state', 'UNDECIDED')
    out['fsck_log'] = fsck.get('path')
    out['fsck_records'] = records
    # ⚠⚠⚠ **全部外置卷**（不只「上面摆着权重的那些」）——
    #   ⇒ ⇒ **健康与取证痕迹要报全部外置卷**（否则「那块盘坏过没有」没人看见）
    ident_all = dict(data.get('volume_identity_all') or {})
    for v in volumes:
        ident_all.setdefault(v, (volumes.get(v) or {}).get('identity') or {})
    external_all = sorted(v for v, rec in ident_all.items()
                          if rec.get('Device Location') == 'External')
    out['external_volumes_all'] = external_all
    volume_fsck = {}
    dirty = []
    for vol in sorted(set(list(external) + list(external_all))):
        ident = ident_all.get(vol) or (volumes.get(vol) or {}).get('identity') or {}
        uuid = ident.get('Volume UUID')
        rec = records.get(uuid) if uuid else None
        volume_fsck[vol] = {
            'volume_uuid': uuid,
            'identity': ident,
            'fsck_state': ('UNDECIDED' if not uuid else
                           ('READ' if rec else 'NO_RECORD')),
            'fsck': rec,
        }
        if rec and rec.get('dirty'):
            dirty.append(vol)
    volume_identity = {}
    for v in sorted(set(list(external) + list(external_all))):
        rec = dict(ident_all.get(v) or (volumes.get(v) or {}).get('identity') or {})
        _mn = _media_name(rec)
        if _mn:
            rec['Media Name'] = _mn
        volume_identity[v] = rec
    out['volume_identity'] = volume_identity
    out['volume_fsck'] = volume_fsck
    out['volumes_dirty'] = sorted(dirty)
    # ⚠⚠⚠⚠⚠ **§5.83：计数版**（声明机制比的是【数】，不是列表）
    #   ⚠ **列表型判据写不进 `路径=值`** ⇒ ⇒ **折成计数** ⇒ ⇒ **才可机检**
    #   ⚠⚠⚠ **只在 READ 路径上给** —— 不可判时**不许**出现 0
    #   （⚠ **0 会被读成「一个都没有」** ⇒ 那是「读不到」被说成了「不存在」）
    # ⚠⚠⚥⚠▣ **⚠ 覆盖不全 ⇒ 这三个数【不可判】**（§5.114）——
    #   ⚠ **有卷读不动 ⇒ 「模型总数」只是一个【下限】**
    #   ⚠ ⇒ ⇒ ⚠ **而它们是【声明面里的指标】**（⚠ 拿来跟文档声明比的是【值】）
    #   ⚠ ⇒ ⇒ ⚠ **下限跟声明值比 ⇒ MISMATCH ⇒ 假红**
    #   ⚠ ⇒ ⇒ ✅ **⇒ 覆盖不全 ⇒ 给 `None`**（⚠ **不可判**，⚠ **不是 0、不是下限**）
    _complete = not (unreadable or missing)
    out['models_count'] = len(models) if _complete else None
    out['models_on_external_volume_count'] = len(on_external) if _complete else None
    out['volumes_dirty_count'] = len(dirty) if _complete else None
    out['counts_are_lower_bound'] = not _complete
    out['unreadable_volumes_count'] = len(unreadable)
    out['verdict'] = 'OK'
    bits = []
    # ⚠⚠⚠ **模型根不存在** ⇒ **可判定的事实** ⇒ 判红（不是「不可判」）
    if data.get('model_root_state') == 'MISSING':
        out['verdict'] = 'DEGRADED'
        bits.append('⚠⚠⚠ **模型根 %s 不存在** ⇒ ⇒ **权重不在那儿**'
                    ' ⇒ ⇒ **App 一个模型都加载不了**' % (data.get('model_root') or '—'))
    if farm_broken:
        out['verdict'] = 'DEGRADED'
        bits.append('⚠⚠⚠ **仓库那份软链农场有 %s 条断链**（共 %s 条软链：%s）'
                    ' ⇒ ⇒ **下一次 `app sync --apply` 会把它们物化进 App 的清单**'
                    ' ⇒ ⇒ **App 的模型清单会塌掉**'
                    % (len(farm_broken),
                       farm_links if farm_links is not None else '?',
                       '、'.join(farm_broken[:5])))
    if farm_unresolved:
        # ⚠ **不可判 ⇒ 只报、不判红**（「缺口不判红」，§5.63）
        bits.append('⚠ **农场另有 %s 条不可判**（目标所在目录读不动 ⇒ '
                    '**既不能算断链，也不能算好**）' % len(farm_unresolved))
    if unresolved:
        out['verdict'] = 'DEGRADED'
        bits.append('⚠⚠⚠ **%d 个模型的软链已经断了**（%s）⇒ ⇒ **投影过期**'
                    ' ⇒ ⇒ **下一次物化会把它们带进 App 的清单**'
                    % (len(unresolved), '、'.join(unresolved[:6])))
    if unreadable:
        out['verdict'] = 'DEGRADED'
        bits.append('⚠⚠⚠ **%d 个卷现在读不动**（%s）⇒ ⇒ **在那个卷上的权重全都读不到**'
                    % (len(unreadable), '、'.join(unreadable)))
    if missing:
        out['verdict'] = 'DEGRADED'
        bits.append('⚠⚠⚠ **%d 个卷现在不见了**（%s）⇒ ⇒ **在那个卷上的权重全都读不到**'
                    % (len(missing), '、'.join(missing)))
    # ⚠⚠⚠⚠ **取证痕迹**（§5.79）：**被判过不干净** ⇒ ⇒ 那是**实证**
    if dirty:
        out['verdict'] = 'DEGRADED'
        bits.append('⚠⚠⚠ **%d 个卷被文件系统判定过「不干净」**（%s）'
                    ' ⇒ ⇒ **这盘出过事，是有痕迹的**'
                    % (len(dirty), '、'.join(dirty)))
    # ⚠⚠⚠ **「无痕迹」不等于「没坏过」** —— 这是本层最容易被误读的一格
    _no_trace = [v for v in sorted(set(list(external) + list(external_all)))
                 if (volume_fsck.get(v) or {}).get('fsck_state') == 'NO_RECORD']
    if _no_trace:
        bits.append('⚠ **%d 个卷没有任何 fsck 痕迹**（%s）'
                    ' ⇒ ⇒ **「没留下痕迹」不等于「没出过事」**'
                    '（⚠ 只读得到日志才敢说「无痕迹」）'
                    % (len(_no_trace), '、'.join(_no_trace)))
    if out.get('fsck_state') in ('MISSING', 'UNDECIDED'):
        bits.append('⚠ **取证日志读不到**（%s）⇒ ⇒ **「这盘坏过没有」不可判**'
                    % out.get('fsck_state'))
    if external:
        bits.append('⚠ **%d/%d 个模型的权重在外置卷上**（%s）'
                    % (len(on_external), len(models),
                       '、'.join(on_external[:6])))
    if out['single_point_failures']:
        bits.append('⚠⚠⚠ **%d 个「只有一条落点」的模型**的权重在外置卷上：%s '
                    '⇒ ⇒ **那个卷一挂 ⇒ 这些模型 100%% 不可用**'
                    % (len(out['single_point_failures']),
                       '、'.join(s['model'] for s in out['single_point_failures'][:6])))
    if out.get('unmatched_external_models'):
        # ⚠ **缺口不判红，但必须报**（§5.63）—— 「连不上名字」不是「不是单点」
        bits.append('⚠ **另有 %d 个外置卷上的模型**（%s）**在路由表里没有同名项**'
                    ' ⇒ ⇒ **它们有没有冗余**不可判**（这一格是同名匹配出来的下界）'
                    % (len(out['unmatched_external_models']),
                       '、'.join(out['unmatched_external_models'][:6])))
    out['detail'] = '；'.join(bits) if bits else '权重都在系统盘上'
    return out


def _volume_roots_on(ssh_alias=None, timeout=60):
    """在**指定机器**上实测已挂载的用户可见卷（只读）。

    ⚠ **归位（§5.15 第十六例）**：挂载点是**那台机器**的事实
    ⇒ ⇒ 本机测到的是本机的卷，对机的卷必须在对机上测。
    ⚠ **测不到 ⇒ 空列表**（⇒ 全部归 `host`）⇒ **不是「没有卷」**。
    """
    if not ssh_alias:
        return candidate_volume_roots()
    script = ("import os,sys,json\n"
              "roots=[]\n"
              "try:\n"
              "    for name in sorted(os.listdir('/Volumes')):\n"
              "        if name.startswith('.'):\n"
              "            continue\n"
              "        p=os.path.join('/Volumes',name)\n"
              "        try:\n"
              "            if os.path.isdir(p):\n"
              "                roots.append(p)\n"
              "        except OSError:\n"
              "            continue\n"
              "except Exception:\n"
              "    pass\n"
              "print(json.dumps(roots))\n")
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
           ssh_alias, pick_remote_python(ssh_alias), '-']
    try:
        proc = _br.run_compat(cmd, input=script, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return []
    out = (proc.stdout or '').strip()
    if proc.returncode != 0 or not out:
        return []
    try:
        roots = json.loads(out.splitlines()[-1])
    except ValueError:
        return []
    return [str(r) for r in roots] if isinstance(roots, list) else []


# ⚠⚠⚠ **卷的身份** —— 「这块盘是谁」必须**实测**，不能靠路径猜（§5.79）
#   ⚠⚠⚠ **实测依据**：`/Volumes/Model` 在 MBP 是 **Lexar NM1090 PRO 2TB · PCIe**，
#   在 mini 是 **`2TB SSD Media` · USB** ⇒ ⇒ **同一个挂载点名，两块不同的物理盘**
#   ⇒ ⇒ **「同名不等于同物」的第六例**（§5.41 的口诀）。
VOLUME_IDENTITY_FIELDS = (
    'Volume Name', 'Volume UUID', 'Device Identifier', 'Device / Media Name',
    'Media Name', 'Bus Protocol', 'Protocol', 'Device Location', 'Internal',
    'Solid State', 'SMART Status', 'File System Personality', 'Mounted',
    'Disk Size', 'Part of Whole', 'APFS Physical Store', 'Physical Store',
)

# ⚠⚠⚠ **取证痕迹的日志路径**（§5.79）——
#   ⚠ **macOS 才有** ⇒ ⇒ 别的系统上读不到 ⇒ ⇒ **「不可判」，不是「没坏过」**。
#   ⚠⚠⚠ **注意 `fsck_apfs_error.log` 这个名字骗人** —— 实测它里面**全是 `result=0` 的行**
#   ⇒ ⇒ **「error log」≠「只记错误」** ⇒ ⇒ **必须按内容判，不能按文件名判**。
FSCK_LOG_CANDIDATES = (
    '/var/log/fsck_apfs_error.log',
    '/var/log/fsck_apfs.log',
)


def _media_name(identity):
    """卷的**介质短名**（**纯函数**）。

    ⚠⚠⚠ **介质名只有一个来源**：`Device / Media Name` —— ⚠ **它只在物理盘上有**
    （实测：卷级 `diskutil info` 与容器级**都没有**）⇒ ⇒ 报告里**只记一个键**，
    短名由这个函数兜上 ⇒ ⇒ **不许在两个地方各写一份**（口径漂移的温床）。
    """
    rec = identity or {}
    return rec.get('Media Name') or rec.get('Device / Media Name')


def select_external_roots(roots, identity):
    """挑出**要探的卷根** —— **只剔「实测为 Internal」的**（**纯函数**）。

    ⚠⚠⚠⚠ **为什么不能「读不到就当系统盘」**（§5.79）：
    身份读不到 ⇒ **不可判** ⇒ ⇒ **必须留下**（否则那块的权重会被算到 `host` 上
    ⇒ ⇒ **「在系统盘上」就是个假归属**）⇒ ⇒ **只剔「实测为 Internal」的**。

    :param roots: 实测到的挂载点列表
    :param identity: ``{挂载点: {字段: 值}}``（`diskutil info` 实测）
    :returns: 要探的卷根列表
    """
    identity = identity or {}
    out = []
    for r in roots or []:
        loc = (identity.get(r) or {}).get('Device Location')
        if loc == 'Internal':
            continue
        out.append(r)
    return out


def is_real_volume_entry(path):
    """`/Volumes` 下的这个条目**是不是一个真正的卷挂载点**（**纯函数**）。

    ⚠⚠⚠ **软链不是「另一个卷」**（§5.79 实测，mini）：
      `/Volumes/Macintosh HD` ⇒ **指向 `/` 的软链**（那是**启动卷的别名**）
      ⇒ ⇒ 把它当独立卷 ⇒ ⇒ **同一块盘被数成两个** ⇒ ⇒ 启动卷本来就归 `host`
      ⇒ ⇒ **软链一律跳过**。
    """
    try:
        if os.path.islink(path):
            return False
    except OSError:
        return False
    return True


# ⚠⚠⚠ **UUID 的形状**（标准 8-4-4-4-12 十六进制）——
#   ⇒ ⇒ **用来挡日志噪声**：⚠ **不验 ⇒ 凭空造出一个卷**。
_UUID_RE = re.compile(
    r'^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-'
    r'[0-9A-Fa-f]{12}$')


def parse_fsck_records(lines):
    """把 `fsck_apfs` 的原始行解析成「哪个卷、被判成什么」（**纯函数**）。

    ⚠⚠⚠ **行格式**（实测 macOS）：
        `dev= uuid=<UUID> vers=... default_ans=n result=0 fp=0 fl=-1 repairs=0 ...`
        `dev=/dev/rdisk1 uuid=00000000-0000-0000-0000-000000000000 ... result=65 ...`

    ⚠⚠⚠⚠⚠ **设备级行必须被排除** ——
    `uuid=00000000-0000-0000-0000-000000000000` 是**设备级**检查（不是卷级）
    ⇒ ⇒ 它**不属于任何卷** ⇒ ⇒ **把它算到某个卷头上 = 编造证据**。

    ⚠⚠⚠ **`result` 才是判据**：实测 `result=65`（`fp=2 fl=156`）＝ **判定不干净**；
    `result=0` ＝ 干净。⚠ **文件名里有 "error" 不代表行里有错误**。

    :param lines: 原始行（可含任意前后缀）
    :returns: ``{uuid: {'checks': n, 'last': ts, 'last_result': int,
      'last_repairs': int, 'dirty': bool, 'results': [...]}}``
    """
    out = {}
    for raw in (lines or []):
        if not isinstance(raw, str) or 'uuid=' not in raw:
            continue
        _uuid = None
        _result = None
        _repairs = None
        _ts = None
        for token in raw.split():
            if token.startswith('uuid='):
                _uuid = token[len('uuid='):].strip().strip(',')
            elif token.startswith('result='):
                try:
                    _result = int(token[len('result='):].strip().strip(','))
                except ValueError:
                    _result = None
            elif token.startswith('repairs='):
                try:
                    _repairs = int(token[len('repairs='):].strip().strip(','))
                except ValueError:
                    _repairs = None
        if not _uuid:
            continue
        # ⚠⚠⚠ **UUID 必须验格式** —— ⚠ **日志里可能有噪声**
        #   ⇒ ⇒ 不验 ⇒ **凭空造出一个卷**（§5.43「候选不是判定」的同族）
        if not _UUID_RE.match(_uuid):
            continue
        # ⚠⚠⚠ **时间戳在行首**（macOS：`Thu Oct 22 16:26:16 2026: dev= ...`）
        _head = raw.split('dev=')[0].strip()
        if _head:
            _ts = _head.rstrip(':').strip()
        rec = out.setdefault(_uuid, {
            'checks': 0, 'last': None, 'last_result': None,
            'last_repairs': None, 'dirty': False, 'results': [],
            'device_level': False})
        if _uuid.strip().upper() == '00000000-0000-0000-0000-000000000000':
            # ⚠⚠⚠ **设备级**（不是卷级）⇒ ⇒ 只计数，**不归属到任何卷**
            rec['device_level'] = True
            rec['checks'] += 1
            if _result is not None:
                rec['results'].append(_result)
                if _result != 0:
                    rec['dirty'] = True
                    if _ts:
                        rec['last'] = _ts
                    rec['last_result'] = _result
            continue
        rec['checks'] += 1
        if _result is not None:
            rec['results'].append(_result)
        if _ts:
            rec['last'] = _ts
        if _result is not None:
            rec['last_result'] = _result
        if _repairs is not None:
            rec['last_repairs'] = _repairs
        if _result is not None and _result != 0:
            rec['dirty'] = True
    return out


def _volume_identity_on(ssh_alias=None, roots=None, timeout=60):
    """实测每个卷的**身份**（UUID / 卷名 / 介质 / 协议 / 是否外置）—— **只读**。

    ⚠ **归位（§5.15 第十六例）**：`diskutil info` 必须在**那台机器**上跑
    ⇒ ⇒ 本机测到的是本机的盘。
    ⚠ **读不到 ⇒ 空映射**（⇒ 「没有身份」**不可判**，**不是「它没有身份」**）。
    """
    roots = list(roots or [])
    if not roots:
        return {}
    script = ("import json,subprocess,sys\n"
              "def info(p):\n"
              "    try:\n"
              "        pr=subprocess.run(['diskutil','info',p],capture_output=True,\n"
              "                        text=True,timeout=10)\n"
              "    except subprocess.TimeoutExpired:\n"
              "        return {'__state__':'UNREADABLE'}\n"
              "    except Exception as exc:\n"
              "        return {'__state__':'UNDECIDED','error':type(exc).__name__}\n"
              "    if pr.returncode!=0:\n"
              "        return {'__state__':'UNDECIDED'}\n"
              "    d={}\n"
              "    for ln in (pr.stdout or '').splitlines():\n"
              "        if ':' not in ln:\n"
              "            continue\n"
              "        k,_,v=ln.partition(':')\n"
              "        d[k.strip()]=v.strip()\n"
              "    return d\n"
              "# ⚠⚠⚠ **路径填进脚本体**，不当命令行参数传 ——\n"
              "#   ⚠ **带空格的路径会被远端 shell 拆开**\n"
              "#   （实测：`/Volumes/Macintosh HD` ⇒ 远端 zsh 拆成两个参数，\n"
              "#   ⚠ **于是 `diskutil info` 收到半截路径** ⇒ 身份读成空）\n"
              "#   ⇒ ⇒ 与 `__ROOTS__` / `__FARM__` 同一个理由（§5.43 那个坑）。\n"
              "VOLPATHS = __VOLPATHS__\n"
              "out={}\n"
              "for p in VOLPATHS:\n"
              "    rec={}\n"
              "    cur=p\n"
              "    seen=set()\n"
              "    # ⚠⚠⚠ **向上遍历到物理盘** —— ⚠ **介质名只在物理盘上**\n"
              "    #   （实测：`diskutil info disk6` 有 `Device / Media Name`，\n"
              "    #   ⚠ **容器 `disk6s2` 与卷 `disk7s1` 都没有**）\n"
              "    #   ⇒ ⇒ 链路：卷 → `APFS Physical Store` → 容器 → `Part of Whole` → 物理盘\n"
              "    for _step in range(6):\n"
              "        r=info(cur)\n"
              "        if not r or r.get('__state__'):\n"
              "            break\n"
              "        for k in ('Volume Name','Volume UUID','Device Identifier',\n"
              "                  'Device / Media Name','Media Name','Bus Protocol',\n"
              "                  'Protocol','Device Location','Internal','Solid State',\n"
              "                  'SMART Status','File System Personality','Mounted',\n"
              "                  'Disk Size','Part of Whole','APFS Physical Store',\n"
              "                  'Physical Store'):\n"
              "            if r.get(k) and k not in rec:\n"
              "                rec[k]=r[k]\n"
              "        if r.get('Device / Media Name'):\n"
              "            break\n"
              "        nxt=(r.get('Part of Whole') or r.get('APFS Physical Store')\n"
              "             or r.get('Physical Store') or r.get('Device Identifier') or '')\n"
              "        nxt=nxt.split()[0] if nxt else ''\n"
              "        if not nxt or nxt in seen:\n"
              "            break\n"
              "        seen.add(nxt)\n"
              "        cur=nxt\n"
              "    out[p]=rec\n"
              "print(json.dumps(out))\n")
    script = script.replace('__VOLPATHS__', json.dumps([str(r) for r in roots]))
    if ssh_alias:
        cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
               ssh_alias, pick_remote_python(ssh_alias), '-']
    else:
        cmd = [pick_local_python(), '-']
    try:
        proc = _br.run_compat(cmd, input=script, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return {}
    out = (proc.stdout or '').strip()
    if proc.returncode != 0 or not out:
        return {}
    try:
        data = json.loads(out.splitlines()[-1])
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    keep = {}
    for path, rec in data.items():
        if not isinstance(rec, dict):
            continue
        keep[path] = {k: rec.get(k) for k in VOLUME_IDENTITY_FIELDS
                      if rec.get(k) is not None}
        # ⚠⚠⚠ **介质名只有一个来源**（`Device / Media Name`，**只在物理盘上**）
        #   ⇒ ⇒ 给一个短名，报告里不必记两个键
        _mn = _media_name(keep[path])
        if _mn:
            keep[path]['Media Name'] = _mn
        if rec.get('__state__'):
            keep[path]['__state__'] = rec['__state__']
    return keep


def _fsck_log_on(ssh_alias=None, timeout=30):
    """在**指定机器**上找 `fsck_apfs` 的日志（**只读**）⇒ 返回路径或 `''`。

    ⚠ **读不到 ⇒ 空串**（⇒ 「没有痕迹」**不可判**，**不是「没坏过」**）。
    """
    if not ssh_alias:
        for cand in FSCK_LOG_CANDIDATES:
            if os.path.exists(cand):
                return cand
        return ''
    script = ("import os,sys,json\n"
              "cands=sys.argv[1:]\n"
              "for c in cands:\n"
              "    try:\n"
              "        if os.path.exists(c):\n"
              "            print(c); break\n"
              "    except OSError:\n"
              "        pass\n")
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
           ssh_alias, pick_remote_python(ssh_alias), '-'] + list(FSCK_LOG_CANDIDATES)
    try:
        proc = _br.run_compat(cmd, input=script, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return ''
    if proc.returncode != 0:
        return ''
    out = (proc.stdout or '').strip().splitlines()
    return out[-1].strip() if out else ''


# ⚠⚠⚠ **仓库那份软链农场**（`models-active/`）在 omlcx 仓里 ——
#   它是 git 跟踪的软链（mode 120000）⇒ ⇒ **部署时会被逐字节原样带走**
#   ⇒ ⇒ 所以它就是「**下一次部署会把什么带上去**」的答案。
MODEL_FARM_CANDIDATES = (
    '~/Workspace/projects/omlxc/models-active',
    '~/Workspace/projects/omlxc-deploy/models-active',
    '~/.local/share/omlxc-deploy/models-active',
)


def _model_farm_on(ssh_alias=None, timeout=60):
    """在**指定机器**上找出软链农场的路径（只读；找不到 ⇒ 空串）。

    ⚠ **归位（§5.15 第十六例）**：农场是**那台机器**上的实物
    ⇒ ⇒ 本机测到的是本机的农场，对机的农场必须在对机上测。
    """
    if not ssh_alias:
        for cand in MODEL_FARM_CANDIDATES:
            p = os.path.expanduser(cand)
            if os.path.isdir(p):
                return p
        return ''
    # ⚠⚠⚠ **候选路径填进脚本体** —— 不能当参数传：远端 **zsh 会把 JSON 的引号吃掉**
    #   ⇒ ⇒ `json.loads` 收到的是坏串（§5.43 同一个坑，本波已经踩了两次）。
    script = ("import os,sys,json\n"
              "cands=json.loads(__CANDS__)\n"
              "found=''\n"
              "for c in cands:\n"
              "    p=os.path.expanduser(c)\n"
              "    if os.path.isdir(p):\n"
              "        found=p\n"
              "        break\n"
              "print(json.dumps(found))\n").replace(
                  '__CANDS__', json.dumps(json.dumps(list(MODEL_FARM_CANDIDATES))))
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
           ssh_alias, pick_remote_python(ssh_alias), '-']
    try:
        proc = _br.run_compat(cmd, input=script, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return ''
    out = (proc.stdout or '').strip()
    if proc.returncode != 0 or not out:
        return ''
    try:
        return str(json.loads(out.splitlines()[-1]) or '')
    except ValueError:
        return ''


def _fill_storage_script(roots, farm, volinfo, fsck_log,
                      deploy_root=INSTALLED_PACKAGE_ROOT,
                      deploy_features=DEPLOY_FEATURES):
    """把**四份事实**填进远端脚本（**纯函数** —— 接线必须可测）。

    ⚠⚠⚠⚠ **为什么必须是「唯一入口」（§5.79 变异 F12/F13 逼出来的）**：
      原来「填事实」这段代码在**宿主函数**里，而**测试自己又内联抄了一份**
      ⇒ ⇒ **测的是测试自己那份，不是生产那份**
      ⇒ ⇒ 变异把生产那份的 `__VOLINFO__` / `__FSCK_LOG__` 填成空
      ⇒ ⇒ **整套测试照样全绿** ⇒ ⇒ 「合同测试全过」是**假的**（§5.78 同一个教训）。
      ⇒ ⇒ **构造脚本只许一个入口**：生产与测试都从这里走。

    ⚠⚠⚠ **四份事实各管一件事**（⚠ 少填一份 ⇒ 那条能力**静默消失**）：
      · `roots`    —— **已挂载卷**（最长前缀归组用）
      · `farm`     —— **仓库那份软链农场**（下一次物化的清单）
      · `volinfo`  —— **卷的身份**（UUID / 介质 / 协议 / 是否外置）
      · `fsck_log` —— **取证痕迹的日志**（`fsck_apfs` 判过哪个卷不干净）

    ⚠ **填进去的是 Python 字面量**（`["/Volumes/Model", ...]`）
      ⇒ 不是 JSON 字符串 ⇒ 脚本里直接当列表用，不 `json.loads`。

    ⚠⚠⚠ **入参不许带默认值** —— `None` 填进去会变成 `null`
      ⇒ ⇒ **那是 JSON 的字面量，不是 Python 的** ⇒ ⇒ 远端 `NameError`
      ⇒ ⇒ **默认值归调用方管**（这里只做「填」）。
    """
    script = STORAGE_SCRIPT
    script = script.replace('__ROOTS__', json.dumps(list(roots)))
    script = script.replace('__FARM__', json.dumps(farm))
    script = script.replace('__VOLINFO__', json.dumps(volinfo))
    script = script.replace('__FSCK_LOG__', json.dumps(fsck_log))
    # ⚠⚠⚠ **部署漂移**（§5.80 第 13 面）：**已装包根** ＋ **特征清单**
    #   ⇒ ⇒ 清单与根**由宿主填进来**（本仓声明 ⇒ CI hermetic）
    script = script.replace('__DEPLOY_ROOT__', json.dumps(deploy_root))
    script = script.replace('__DEPLOY_FEATURES__',
                            json.dumps([list(f) for f in deploy_features]))
    # ⚠⚠⚠⚠⚠ **部署探测的【唯一实现】拼进远端脚本**（§5.80 第 13 面）
    #   ⇒ ⇒ **同一份字节**既进远端、又被合同测试直接执行
    #   ⇒ ⇒ ⇒ **不可能分叉**（分叉 ⇒ 一处改了另一处没改 ⇒ 假绿）
    #   ⚠⚠⚠⚠⚠ **必须在这之前拼** —— 拼进来的代码里若还有占位符，
    #   ⇒ ⇒ **那些占位符也要被后面那几行替换掉**（否则远端 `NameError`）
    script = script.replace('__DEPLOY_BLOCK__', DEPLOY_PROBE_BLOCK)
    # ⚠⚠⚠⚠ **漏替换一个占位符 ⇒ 远端 `NameError` ⇒ 整层静默死掉**
    #   ⇒ ⇒ 在**这里**兜住（而不是等远端报错）—— §5.79 踩过：
    #   测试内联建脚本时漏替换 ⇒ **测试自己先炸**（形态不对）。
    for _ph in SCRIPT_PLACEHOLDERS:
        if _ph in script:
            raise RuntimeError('远端脚本占位符没替换干净：%s' % _ph)
    return script


def _build_storage_script(ssh_alias=None):
    """把**宿主实测到的事实**填进远端脚本，返回**填好的脚本**。

    ⚠⚠⚠ **为什么把「填」与「跑」拆开**（§5.78 补测）：
      `probe_storage()` 一口气做完 ⇒ ⇒ **接线（填哪个卷根、填哪个农场）
      没有任何测试咬得住** ⇒ ⇒ 变异打不中 ⇒ ⇒ 「合同测试全过」是**假的**。
      ⇒ ⇒ 这里单独暴露一个**纯函数**（只填不跑）⇒ ⇒ 可以直接断言。

    ⚠ **归位（§5.15 第十六例）**：卷根与农场都是**那台机器**的事实
      ⇒ ⇒ 本机测到的是本机的，对机的必须在对机上测。

    :returns: 填好 `__ROOTS__` / `__FARM__` / `__VOLINFO__` / `__FSCK_LOG__` 的脚本文本
    """
    # ⚠ **卷根必须在「跑 omlxcd 的那台」上实测** —— 挂载点是**那台机器**的事实
    #   ⇒ ⇒ 本机测到的是**本机的卷**，不是对机的卷（§5.15 第十六例）。
    roots = _volume_roots_on(ssh_alias)
    # ⚠⚠⚠ **卷的身份**（§5.79）：宿主用 `diskutil info`（**只读**）实测后填进来
    #   ⇒ ⇒ **不能靠路径猜**（「同名不等于同物」）
    volinfo = _volume_identity_on(ssh_alias, roots)
    # ⚠⚠⚠⚠ **「外置」必须由实测决定**（`Device Location`）—— ⚠ **不是靠路径猜**
    #   ⇒ ⇒ 实测 **Internal** 的（系统卷、Recovery、快照挂载点）**剔掉**
    #   ⚠⚠⚠ **但「身份读不到」的必须留下** —— ⚠ **因为读不到就当成系统盘 = 假归属**
    #   ⇒ ⇒ **只剔「实测为 Internal」的**（§5.60：读不到 ≠ 0 ≠ 不在内置）。
    kept = select_external_roots(roots, volinfo)
    volinfo = {k: v for k, v in volinfo.items() if k in kept}
    # ⚠ **农场路径填进脚本体**（不能当参数传 —— 路径里有空格会被远端 shell 拆开）
    farm = _model_farm_on(ssh_alias)
    # ⚠⚠⚠ **取证痕迹的日志**（§5.79）：`fsck_apfs` 判过哪个卷不干净
    fsck_log = _fsck_log_on(ssh_alias)
    # ⚠⚠⚠⚠ **唯一的填法**（§5.79 变异 F12/F13 逼出来的）：
    #   **生产与测试都从这里走** ⇒ ⇒ 测试不再自己抄一份
    #   ⇒ ⇒ 「填进去的事实对不对」这件事**只有一处实现** ⇒ ⇒ 测得准。
    #   ⚠ **默认值归调用方**（`None` 会变成 JSON 的 `null` ⇒ 远端 `NameError`）。
    return _fill_storage_script(list(kept), farm or '', volinfo or {},
                                fsck_log or '')


def _storage_cmd(ssh_alias=None, settings_rel=OMLX_APP_SETTINGS_REL):
    """构造第 11 层的执行命令（**纯函数** —— 接线必须可测）。

    ⚠⚠⚠ **argv[3] 那个解释器不许省** —— 它是**子进程用的那个**：
    ⚠ **不许取当前解释器**（既有可移植性合同）⇒ ⇒ 必须由宿主指定
    ⇒ ⇒ ⚠ **省掉它 ⇒ 脚本退回 `python3`** ⇒ ⇒ **在 3.9 的机器上就是那个静默降级**
    ⇒ ⇒ **所以「传没传」必须被测试盯住**（⚠ 变异 N05 就是这么漏的：
    **在测试机上两者等价 ⇒ 等价变异 ⇒ 无效变异** ⇒ ⇒ 必须换一个**不依赖本机**的判据）。

    :returns: 命令参数列表
    """
    if ssh_alias:
        interp = pick_remote_python(ssh_alias)
        return ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
                ssh_alias, interp, '-', settings_rel, '8', interp]
    interp = pick_local_python()
    return [interp, '-', settings_rel, '8', interp]


def probe_storage(ssh_alias=None, settings_rel=OMLX_APP_SETTINGS_REL,
                  timeout=120):
    """读 **App 的权重落在哪个卷上**（§5.78）—— 只读。

    ⚠ **归位（§5.72）**：权重在**跑 omlxcd 的那台**（MBP）⇒
      对机路由表 ⇒ 经对机 SSH 跑；本机路由表 ⇒ 本机跑。
    ⚠ **读不到 ⇒ 不可判**（不是「没有外置卷」）。
    """
    script = _build_storage_script(ssh_alias)
    cmd = _storage_cmd(ssh_alias, settings_rel)
    # ⚠⚠⚥⚠▣ **⚠ 这里原本用 `subprocess.run(timeout=)`** ——
    #   ⚠ **POSIX 上它超时后调 `process.wait()`（无限等）**
    #   ⇒ ⇒ ⚠ **SSH 客户端卡住 ⇒ 探针卡住** ⇒ ⇒ ⚠ **那一轮读数全丢**
    #   ⇒ ⇒ ✅ **⇒ 走共享实现**（⚠ **杀完就走，放弃回收**）
    run = _br.run_bounded(cmd, timeout=timeout, input=script)
    if run['status'] != _br.STATUS_OK:
        return {'state': 'READ_ERROR',
                'detail': ('超时（%ds）' % timeout
                           if run['status'] == _br.STATUS_TIMEOUT
                           else '跑不动：%s' % run['status']),
                'verdict': 'UNDECIDED'}
    out = (run['stdout'] or '').strip()
    if run['returncode'] != 0 or not out:
        # ⚠⚠⚥⚠▣ **⚠ 这里原本写的是 `proc.stderr`** ——
        #   ⚠ **⚠ `proc` 在本函数里【从来没被赋值】**（⚠ §5.114 迁移时留下的）
        #   ⇒ ⇒ ⚠ **走这条路 ⇒ `NameError` ⇒ 探针崩掉**
        #   ⇒ ⇒ ⚠ **而这条路【正是挂载挂了以后的常态】**（⚠ 退出码 0 但没输出）
        #   ⇒ ⇒ ✅ **⇒ 改成共享实现那份结果里的 `stderr`**
        return {'state': 'READ_ERROR',
                'detail': (run['stderr'] or '').strip()[:200] or '无输出',
                'verdict': 'UNDECIDED'}
    try:
        data = json.loads(out.splitlines()[-1])
    except ValueError:
        return {'state': 'READ_ERROR', 'detail': '解析失败', 'verdict': 'UNDECIDED'}
    return data


def probe_endpoints(urls, ssh_alias=None, timeout=120):
    """在**指定宿主**上读这些端点的 `/v1/models` —— **只发 GET**。

    ⚠ **端点必须归位测**：`127.0.0.1` 的端点只在对机宿主上才是「对机的」；
    在 mini 上测 `127.0.0.1` 量的是 **mini 自己**。
    这与「同一个探针换位置就是换读数」是同一件事（§5.15 第十六例）。
    """
    if not urls:
        return []
    script = ENDPOINT_SCRIPT.replace('__URLS__', json.dumps(list(urls)))
    if ssh_alias:
        cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
               ssh_alias, pick_remote_python(ssh_alias), '-']
    else:
        cmd = [pick_local_python(), '-']
    try:
        proc = _br.run_compat(cmd, input=script,
                              capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return [{'url': u, 'state': 'ERROR', 'error': str(exc)[:80],
                 'models': None, 'model_ids': []} for u in urls]
    out = (proc.stdout or '').strip()
    if proc.returncode != 0 or not out:
        return [{'url': u, 'state': 'ERROR', 'models': None, 'model_ids': [],
                 'error': (proc.stderr or '').strip()[:120]} for u in urls]
    try:
        return json.loads(out.splitlines()[-1])
    except ValueError as exc:
        return [{'url': u, 'state': 'ERROR', 'models': None, 'model_ids': [],
                 'error': '解析失败: %s' % exc} for u in urls]


def probe_endpoint(url, timeout=8):
    """读一个推理端点的 `/v1/models` —— **只发 GET**。"""
    import urllib.error
    import urllib.request
    try:
        with urllib.request.urlopen(url.rstrip('/') + '/v1/models',
                                    timeout=timeout) as r:
            data = json.loads(r.read(2_000_000).decode('utf-8', 'replace'))
    except urllib.error.HTTPError as exc:
        return {'url': url, 'state': 'HTTP_ERROR', 'http_status': exc.code,
                'models': None}
    except Exception as exc:
        return {'url': url, 'state': 'UNREACHABLE', 'error': type(exc).__name__,
                'models': None}
    items = data.get('data') if isinstance(data, dict) else None
    ids = []
    for m in (items or []):
        if isinstance(m, dict) and m.get('id'):
            ids.append(str(m['id']))
    return {'url': url, 'state': 'READ', 'models': len(ids), 'model_ids': ids}


# ── 交叉判定 ───────────────────────────────────────────────────────

def key_fingerprint_of(collected):
    """从一份采集结果里取「运行进程 env 的 key 指纹」。

    ⚠ **只认进程 env**：Keychain 那条在锁着的上下文里会读不到，
    拿它当准会得出「MBP 没有 key」的错误结论。
    """
    if not collected:
        return None
    kf = (collected.get('key_fingerprints') or {})
    rec = kf.get('process_env') or {}
    if rec.get('state') != 'READ':
        return None
    return rec.get('fingerprint_sha256_%d' % FINGERPRINT_LEN)


def compare_keys(local, peer):
    """两台网关的 key 是否**同一把**。

    * 都是 READ 且指纹相同 ⇒ **共用**（安全项成立）
    * 都是 READ 且不同 ⇒ 各自一把
    * 任一读不到 ⇒ **None（读不到，不是「不共用」）**
    """
    lf = key_fingerprint_of(local)
    pf = key_fingerprint_of(peer)
    if lf is None or pf is None:
        return {'verdict': 'UNDECIDED', 'local_fingerprint': lf,
                'peer_fingerprint': pf,
                'detail': '有一侧读不到运行进程 env 的 key ⇒ '
                          '**读不到 ≠ 不共用**'}
    if lf == pf:
        return {'verdict': 'SHARED', 'local_fingerprint': lf,
                'peer_fingerprint': pf,
                'detail': '两台网关**共用同一把 key** —— 一台泄露即两台泄露，'
                          '且无法从服务端区分调用来源'}
    return {'verdict': 'DISTINCT', 'local_fingerprint': lf,
            'peer_fingerprint': pf, 'detail': '两台各有一把不同的 key'}


def endpoint_ambiguity(endpoint_results):
    """**同一个模型名出现在几台机器上** —— 这就是「落点由谁定」。

    路由表只管它声明的那几条落点；端点实际报出来的模型名若在多台机器上重复，
    那么**落点就不由路由表决定**（LM Link 池自己决定）。
    """
    seen = {}
    for e in endpoint_results or []:
        if e.get('state') != 'READ':
            continue
        for mid in e.get('model_ids') or []:
            seen.setdefault(mid, []).append(e.get('url'))
    shared = {m: urls for m, urls in seen.items() if len(urls) > 1}
    return {'endpoints_read': sum(1 for e in endpoint_results or []
                                  if e.get('state') == 'READ'),
            'distinct_model_names': len(seen),
            'shared_model_names': len(shared),
            'shared_examples': dict(list(sorted(shared.items()))[:10])}


# ── 逐条落点核对：「声明的落点真在它声明的端点上」 ──────────────────
#
# ⚠ 这一层以前是**不可判**的：探针只读了路由表的**计数**（33 条落点），
# 却**没把每条落点拿去向它自己声明的端点核对**。
# 「端点 6/6 全 READ」只证明**端点活着**，不证明**它供得上路由表要的那些模型**。

PLACEMENT_EXACT = 'EXACT'                      # 后端确实以这个名字提供该模型
PLACEMENT_ALIAS = 'ALIAS'                      # 有这个模型，但名字对不上
PLACEMENT_NOT_LOADED = 'NOT_LOADED'            # 库存里有，当前**没加载** ⇒ 缺口
PLACEMENT_NOT_LOADED_MAYBE = 'NOT_LOADED_MAYBE'  # 名字近似，可能已下载 ⇒ 缺口
PLACEMENT_NOT_LOADED_UNREACHABLE = 'NOT_LOADED_UNREACHABLE'  # 库存里有，**但按需加载走不通** ⇒ **矛盾**
PLACEMENT_HARD_MISSING = 'HARD_MISSING'        # 端点与库存**都没有** ⇒ **矛盾**
PLACEMENT_DANGLING_BACKEND = 'DANGLING_BACKEND'  # 落点指向的后端不存在 ⇒ **矛盾**
PLACEMENT_UNKNOWN_MODEL = 'UNKNOWN_MODEL'      # 落点引用的模型不在声明里 ⇒ **矛盾**
PLACEMENT_NO_BACKEND_MODEL = 'NO_BACKEND_MODEL'  # 落点没写后端面名字 ⇒ **缺口**
PLACEMENT_UNREADABLE = 'ENDPOINT_UNREADABLE'  # 端点读不到 ⇒ **缺口**
PLACEMENT_NOT_PROBED = 'NOT_PROBED'            # 这个端点根本没测 ⇒ **缺口**

#: **矛盾**（声明 ≠ 实测，且**不可能**靠「加载一下」救回来）—— 判红
PLACEMENT_CONTRADICTIONS = (PLACEMENT_HARD_MISSING, PLACEMENT_DANGLING_BACKEND,
                            PLACEMENT_UNKNOWN_MODEL,
                            PLACEMENT_NOT_LOADED_UNREACHABLE)
#: **缺口**（读不到 / 没测 / 只是没加载）—— **不判红**
PLACEMENT_GAPS = (PLACEMENT_NO_BACKEND_MODEL, PLACEMENT_UNREADABLE,
                  PLACEMENT_NOT_PROBED, PLACEMENT_NOT_LOADED,
                  PLACEMENT_NOT_LOADED_MAYBE)

#: **哪些后端 kind 的「按需加载」必须走控制通道**（§5.48，从 omlxc 源码推导）：
#:
#: · `lm_studio` / `lm_link` ⇒ **必须**有控制通道 ——
#:   `adapters/lmstudio.py:802` 的 `lms load` 走 `_run_control` → `_ssh_argv`（`:277-283`）
#:   ⇒ **没有 `ssh_target` 就抛 `UNSUPPORTED`** ⇒ **按需加载根本发不出去**。
#:   ⚠ **而且它还只认「已加载」**（`:764-776`：清单里没有 ⇒ 直接拒绝加载）⇒ **双重锁**。
#: · `omlx_app` ⇒ 走 oMLX 自己的 API（`adapters/omlx_app.py:433`）⇒ **不需要控制通道**。
#: · `ollama` ⇒ 走 Ollama 自己的 API（`adapters/ollama.py:542` ⇒ `POST /api/generate`）⇒ **不需要**。
#:
#: ⇒ **「装了没加载」只有在「这个后端按需加载走不通」时才是矛盾**；
#:   否则它是**缺口**（真能靠按需加载救回来）⇒ **不判红**。
CONTROL_CHANNEL_REQUIRED_KINDS = ('lm_studio', 'lm_link')


# ── §5.72：控制通道的两种形态 ＋ 第四类盲区 `WRONG_TARGET` ───────────────
#
# ⚠⚠⚠ **这一段全是 §5.71 逼出来的**：
#   §5.71 实测 mini 上 **7 条落点绿着、服务的是另一台机器的模型副本**；
#   而 §5.72 复查时又发现探针**自己**在报假红（只认 SSH ⇒ 本机落点被判「永远用不上」）。
#   ⇒⇒ **两件事都是「身份」问题**：控制通道有没有、这个端点是不是那台机器。

def _is_loopback_host(value):
    """`base_url` 的主机是不是**回环地址**（**omlcx 同款口径**）。

    ⚠⚠⚠⚠ **它和本文件里既有的 `_is_loopback_url`（`:679`）不是同一个口径** ———
    既有那个是**字符串前缀**判定（`http://127.` / `http://localhost` / …），
    用于**端口归属层**；⚠ **我第一版把它直接改掉了 ⇒ 那个既有层的语义被静默改掉**
    ⇒ ⇒ **同名不同义 ⇒ 遮蔽 ⇒ 静默漂移**（§5.72 实测踩到）⇒ ⇒ **现在两个口径分开命名**：
    · `_is_loopback_url`（既有 · 端口归属层 · **前缀口径** · `localhost` **算**本机）
    · `_is_loopback_host`（新增 · 控制通道 ＋ 落点归属 · **omlcx 同款** · `localhost` **不算**回环）

    ⚠⚠ **为什么这一层必须用 omlcx 同款口径**（`composition.py:1748`）——
    它要求**主机名能解析成 IP 且 `is_loopback`** ⇒ ⇒ **`localhost` 不算回环**
    （`ipaddress.ip_address('localhost')` 抛 `ValueError` ⇒ 那个函数返回 `False`）。
    ⇒ **两边口径不一样 ⇒ 同一个后端在两套系统里一个算本机、一个算远端** ⇒ 又是一处「缝隙」。

    ⚠ **不能用「字符串里有 127.0.0.1」这种判法** —— 那是 §5.71 记过的坑：
    地址是**机器相对的**，判法必须落在**语义**上，不是落在**字面量**上。
    """
    try:
        host = urlsplit(value or '').hostname
        return bool(host) and ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def _is_loopback_address(value):
    """一个**裸地址**是不是回环（`127.0.0.0/8` / `::1`）。"""
    try:
        return ipaddress.ip_address((value or '').strip()).is_loopback
    except ValueError:
        return False


def _has_local_control(binfo):
    """**本地控制**存在吗（§5.69 的 E4）—— 回环 ＋ `lms_executable` 是绝对路径。

    ⚠ **绝对路径是硬前提**（§5.69 实测）：launchd 的 `PATH` 不含 `~/.local/bin`
    ⇒ 相对路径在守护进程里**根本找不到 `lms`** ⇒ 判「有本地控制」就是**假绿**。
    ⇒ ⇒ **三个条件缺一不可**：回环 · 存在 · 绝对路径。
    """
    if not binfo.get('lms_executable_present'):
        return False
    if not binfo.get('lms_executable_absolute'):
        return False
    return _is_loopback_host(binfo.get('base_url'))


def _control_channel_available(binfo):
    """这个后端的**按需加载走得通吗** —— SSH **或** 本地控制。

    ⚠⚠ **§5.72 的假红就在这个函数里**：只认 SSH ⇒ **本机那批落点被误判成「永远用不上」**
    ⇒ 实测 MBP 上 **7 条**（`127.0.0.1:1234`）⇒ 而 §5.69 已实测它们**能真冷启动**
    （HTTP 200 / 14 秒 · `ttlMs` ＋ `identifier` ⇒ 受控加载）⇒ ⇒ **探针在骗人**。

    ⚠⚠⚠ **返回三态** —— `True` / `False` / **`None`（读不到）**：
    `control_endpoint` **为 `None` 表示「读不到」**（不是「没有」）
    ⇒ ⇒ **读不到时必须返回 `None`** ⇒ 调用方只判 `is False`
    ⇒ ⇒ 否则「读不到」会被压成「没有」⇒ ⇒ **那是假红**（推广规则第六十三版）。
    ⇒ ⚠ **本地控制也可能是唯一证据** —— 即使 SSH 读不到，
    **本地控制能证明时就算「有」**（§5.69：loopback ⇒ 不用 SSH）。
    ⇒ ⚠ **「没有 `lms_executable_*` 字段」＝ 没有本地控制**（不是「读不到」）：
    真机采集脚本**总是**输出这两个布尔字段 ⇒ 字段缺席只出现在旧形状/夹具里
    ⇒ ⇒ 按「没有本地控制」处理 ⇒ **既有语义不变**。
    """
    ssh_raw = binfo.get('control_endpoint')
    if ssh_raw:
        return True
    if _has_local_control(binfo):
        return True
    if ssh_raw is None:
        return None                      # 读不到 ⇒ 不判
    return False                         # 明确没有 SSH，也没有本地控制


def _resolve_self_node(node_addresses, local_addresses):
    """**「这台机器」是哪个节点？** —— 用**唯一地址**认，**不许用回环**。

    ⇒ 回环地址每台机器都有 ⇒ 它**不是身份**（推广规则第一百五十七版 · §5.71）
    ⇒ ⇒ **只在本机这一侧剔回环就够了** —— 节点那一侧声明的回环地址
    ⇒ ⇒ **天然匹配不上**（本机集合里已经没有回环了）⇒ ⇒ **不需要第二道过滤**
    ⇒ ⇒ ⚠ **两处都过滤就等于「这道判据测不出来」**（§5.72 的 M4 变异实测：
    ⇒⇒ 去掉其中任何一处，行为**完全不变** ⇒ ⇒ **等价变异 ⇒ 无效变异**）
    ⇒ ⇒ **所以这里只留一处** ⇒ ⇒ **变异必须打在唯一的那一处上**。
    ⇒ ⇒ 认不出来 ⇒ 返回 `None` ⇒ **不可判**（读不到 ≠ 没问题 · 推广规则第六十三版）
    ⇒ ⇒ **不许拿「猜一个」当判定** —— §5.65 已经吃过「候选不是判定」的亏。

    ⚠ 认出**多个**节点时也返回 `None` ⇒ 同样是**不可判**，不是「都错」。
    """
    local = {a for a in (local_addresses or [])
             if a and not _is_loopback_address(a)}
    if not local:
        return None
    hits = []
    for nid, addrs in (node_addresses or {}).items():
        if local & {a for a in (addrs or []) if a}:
            hits.append(nid)
    if len(hits) != 1:
        return None
    return hits[0]


#: 「库存里有」的**相似度门槛** —— 太松会把 `embedding` 匹到
#: `embeddinggemma-2:latest` 上（那是两个模型）。
_INVENTORY_SIMILARITY = 0.6


def _norm_url(url):
    return (url or '').strip().rstrip('/')


def _basename(name):
    """取最后一段（`zai-org/glm-4.6v-flash` → `glm-4.6v-flash`）。"""
    return (name or '').strip().lower().rsplit('/', 1)[-1]


def _inventory_match(bm, inventory):
    """落点的后端面名字在库存清单里算不算「已下载」。

    返回 `('EXACT', key)` / `('FUZZY', key)` / `None`。

    ⚠ **相似度门槛是必要的**：`embedding` 是 `embeddinggemma-2:latest` 的子串，
    不设门槛就会把一个**真没有**的模型误判成「已下载未加载」。
    """
    if not bm:
        return None
    want = str(bm).strip().lower()
    want_base = _basename(want)
    keys = [str(k).strip().lower() for k in (inventory or [])]
    for k in keys:
        if k == want or _basename(k) == want_base:
            return ('EXACT', k)
    for k in keys:
        kb = _basename(k)
        for a, b in ((want, k), (want_base, kb)):
            if not a or not b:
                continue
            short, long = (a, b) if len(a) <= len(b) else (b, a)
            if short in long and len(short) / float(len(long)) >= _INVENTORY_SIMILARITY:
                return ('FUZZY', k)
    return None


def verify_placements(route, endpoints):
    """**逐条核对「声明的落点真在它声明的端点上」**。

    口径（**量的口径与数的来源写在同一句话里**）：
    **分母**＝路由表声明的落点条数；
    **分子**＝在该落点自己声明的端点上，实测能以 `backend_model_id`
    （后端面名字）拿到该模型的那几条。

    ⚠ **必须用 `backend_model_id` 而不是 `model_id` 去比**：
    `model_id` 是**路由层**的名字，`backend_model_id` 才是**后端认**的名字
    —— 两者是**两个不同的名字空间**，拿错就会得到一个假的「全都不存在」。

    ⚠ **「端点没有」还要再分一层**：
    `/v1/models` 在 LM Studio 上只列**已加载**的模型 ⇒ 「不在清单里」
    **不等于**「没装」。所以还要读一份**库存清单**（`/api/v1/models`）：
      · 库存里**精确**有 ⇒ **装了没加载**
      · 库存里**没有** ⇒ **模型压根没有**（**矛盾，判红**）
    没有库存接口的后端（Ollama 等）⇒ served 清单就是全部 ⇒ 不在即真没有。

    ⚠⚠⚠ **「装了没加载」还要再分一层**（§5.48）—— **它到底能不能被救回来**：
    「装好了却永远用不上」**不是缺口，是矛盾**。
    ⇒ 判据**从 omlxc 源码推导**：**只有 `lm_studio` / `lm_link` 的按需加载必须走控制通道**
    （`adapters/lmstudio.py:802` `_run_control` → `_ssh_argv:277-283`：无 `ssh_target` ⇒ `UNSUPPORTED`）
    ⇒ **该 kind 的后端没有 `control_endpoint` ⇒ JIT 发不出去 ⇒ 永远用不上 ⇒ 判红**。
    ⇒ 而 `omlx_app` / `ollama` 走各自后端 API ⇒ **不需要控制通道** ⇒ 仍是**缺口，不判红**。
    ⚠ **kind 或控制通道读不到 ⇒ 按「缺口」处理**（**读不到 ≠ 判定**）。

    ⚠ **矛盾判红、缺口不判红**：
    端点读不到 / 根本没测 ⇒ **读不到 ≠ 不存在**，只报缺口，不算失败。
    """
    out = {
        'verdict': 'UNDECIDED',
        'detail': '',
        'total': 0, 'exact': 0, 'alias': 0, 'hard_missing': 0,
        'not_loaded': 0, 'not_loaded_maybe': 0,
        'contradictions': 0, 'gaps': 0, 'unverifiable': 0,
        'served_rate': None, 'available_rate': None,
        # ⚠⚠⚠⚠ **§5.72**：第四类盲区 `WRONG_TARGET`（「连上了，但不是那个东西」）
        'wrong_target': 0, 'wrong_target_judged': 0, 'wrong_target_examples': [],
        'available_rate_strict': None, 'available_rate_strict_detail': '',
        'local_identity': {'state': 'UNDECIDED', 'self_node_id': None},
        'by_status': {}, 'per_backend': {}, 'missing_examples': [],
        'unrouted_inventory': {'count': 0, 'distinct_names': 0, 'examples': []},
        'items': [],
    }
    if not route or route.get('state') != 'READ':
        out['detail'] = '路由表读不到 ⇒ 这一层**不可判**（读不到 ≠ 没有落点）'
        return out
    details = route.get('placements_detail')
    if not details:
        out['detail'] = '路由表里没有 `placements_detail` ⇒ 这一层**不可判**'
        return out

    declared_models = set(route.get('model_ids') or [])
    # ⚠⚠ **「按需加载能不能救回来」取决于后端 kind ＋ 有没有控制通道**（§5.48）——
    #   `lm_studio` / `lm_link` 的 `lms load` **必须有控制通道**
    #   （`adapters/lmstudio.py:802` → `_ssh_argv:277-283`：无 ssh_target ⇒ UNSUPPORTED）
    #   ⇒ **没控制通道 ⇒ 装了没加载的模型永远用不上** ⇒ 那是**矛盾**不是缺口。
    #   `omlx_app` / `ollama` 走各自后端 API ⇒ 不需要 ⇒ 仍是**缺口**。
    # ⚠⚠⚠ **§5.72 订正**：控制通道**有两种** —— **SSH**（`control_endpoint`）**或本地**
    #   （§5.69 的 E4：回环 ⇒ `lms` 直跑，**不开 SSH**）⇒ ⇒ **只认 SSH 就是假红**。
    # ⚠ **读不到 kind / 控制通道 ⇒ 一律按「缺口」处理**（**读不到 ≠ 判定**）。
    backend_info = {}
    for b in (route.get('backend_list') or []):
        if isinstance(b, dict) and b.get('id'):
            backend_info[b['id']] = b
    # ⚠⚠⚠ **第四类盲区 `WRONG_TARGET` 的判据**（§5.71 实测 · §5.72 落地）——
    #   「**本机**」必须被**证明**：回环后端**必须**挂在**本机**那个节点下。
    #   ⇒ **只有能证明「本机是哪个节点」时才判**；认不出来 ⇒ **不可判**（不判红）。
    self_node_id = _resolve_self_node(route.get('node_addresses'),
                                      route.get('local_addresses'))
    out['local_identity'] = {
        'state': 'READ' if self_node_id else 'UNDECIDED',
        'self_node_id': self_node_id,
        'local_addresses': list(route.get('local_addresses') or []),
        'node_addresses': dict(route.get('node_addresses') or {}),
        'detail': ('本机节点＝**%s**' % self_node_id if self_node_id else
                   '**本机身份不可判**（没有节点用**唯一地址**证明「这就是本机」'
                   '⇒ 回环不是身份）⇒ ⇒ **不判红**（读不到 ≠ 没问题）'),
    }
    ep_index = {}
    for e in endpoints or []:
        u = _norm_url(e.get('url'))
        if u and u not in ep_index:
            ep_index[u] = e

    items = []
    per_backend = {}
    for pl in details:
        base = _norm_url(pl.get('base_url'))
        mid = pl.get('model_id')
        bm = pl.get('backend_model_id')
        known = pl.get('backend_known')
        if known is None:
            known = bool(base)
        ep = ep_index.get(base)
        inv_hit = None
        if not known:
            status = PLACEMENT_DANGLING_BACKEND
        elif mid and declared_models and mid not in declared_models:
            status = PLACEMENT_UNKNOWN_MODEL
        elif not bm:
            status = PLACEMENT_NO_BACKEND_MODEL
        elif ep is None:
            status = PLACEMENT_NOT_PROBED
        elif ep.get('state') != 'READ':
            status = PLACEMENT_UNREADABLE
        else:
            ids = ep.get('model_ids') or []
            if bm in ids:
                status = PLACEMENT_EXACT
            elif mid and mid in ids:
                status = PLACEMENT_ALIAS
            else:
                if ep.get('inventory_state') == 'READ':
                    inv_hit = _inventory_match(bm, ep.get('inventory'))
                    if inv_hit and inv_hit[0] == 'EXACT':
                        status = PLACEMENT_NOT_LOADED
                    elif inv_hit:
                        status = PLACEMENT_NOT_LOADED_MAYBE
                    else:
                        status = PLACEMENT_HARD_MISSING
                else:
                    # 没有库存接口 ⇒ served 清单就是全部 ⇒ 不在即真没有
                    status = PLACEMENT_HARD_MISSING
            # ⚠⚠ **「装了没加载」还要看**按需加载走不走得通**（§5.48）——
            #   `lm_studio` / `lm_link` 没有控制通道 ⇒ **JIT 发不出去**
            #   ⇒ 那条模型**永远用不上** ⇒ **矛盾**（不是缺口）。
            # ⚠⚠⚠ **§5.72 订正**：控制通道**有两种** —— **SSH**（`control_endpoint`）
            #   **或本地**（§5.69 的 E4：回环 ⇒ `lms` 直跑，**不开 SSH**）
            #   ⇒ ⇒ **只认 SSH ⇒ 本机那 7 条被误判成「永远用不上」⇒ 假红**。
            # ⚠ **kind 或控制通道读不到 ⇒ 保持「缺口」**（读不到 ≠ 判定 ⇒ 不判红）。
            if status == PLACEMENT_NOT_LOADED:
                binfo = backend_info.get(pl.get('backend_id')) or {}
                kind = str(binfo.get('kind') or '').strip().lower()
                has_control = _control_channel_available(binfo)
                if (kind in CONTROL_CHANNEL_REQUIRED_KINDS
                        and has_control is False):
                    status = PLACEMENT_NOT_LOADED_UNREACHABLE
        # ⚠⚠⚠⚠ **第四类盲区 `WRONG_TARGET`**（§5.71 实测 · §5.72 落地）——
        #   **回环后端必须挂在「本机」那个节点下**；挂到别的节点下 ⇒
        #   **连上了，但不是那个东西**（mini 上 7 条绿着服务错机器的实测）。
        #   ⇒ **只在能证明「本机是哪个节点」时才判**（`self_node_id is not None`）；
        #   ⇒ **不可判时绝不判红**（读不到 ≠ 没问题 · 推广规则第六十三版）。
        #   ⚠ **这是独立于「模型在不在」的一个轴** —— 模型可能**真的在那台机器上**，
        #     只是那台机器**不是它声明的那台** ⇒ ⇒ 所以**不改 `status`**，
        #     而是**另起一个字段 ＋ 另一个口径的比率**（§0.1 的「必须分层报」纪律）。
        wrong_target = False
        wrong_target_node = None
        if self_node_id is not None and _is_loopback_host(base):
            bnode = (backend_info.get(pl.get('backend_id')) or {}).get('node_id')
            if bnode and bnode != self_node_id:
                wrong_target = True
                wrong_target_node = bnode
        rec = {'placement_id': pl.get('placement_id'), 'model_id': mid,
               'backend_model_id': bm, 'base_url': base, 'status': status,
               'wrong_target': wrong_target}
        if wrong_target:
            rec['wrong_target_node'] = wrong_target_node
            rec['self_node_id'] = self_node_id
        if inv_hit:
            rec['inventory_match'] = {'kind': inv_hit[0], 'key': inv_hit[1]}
        items.append(rec)
        out['by_status'][status] = out['by_status'].get(status, 0) + 1
        if wrong_target:
            out['wrong_target'] = out.get('wrong_target', 0) + 1
            out['wrong_target_examples'] = out.get('wrong_target_examples', [])
            if len(out['wrong_target_examples']) < 12:
                out['wrong_target_examples'].append(
                    {'placement_id': rec['placement_id'],
                     'declared_node': wrong_target_node,
                     'self_node': self_node_id,
                     'base_url': base})
        slot = per_backend.setdefault(
            base or '?', {'declared': 0, 'exact': 0, 'alias': 0, 'missing': 0,
                          'not_loaded': 0, 'not_loaded_unreachable': 0,
                          'unverifiable': 0,
                          'endpoint_models': None, 'endpoint_inventory': None,
                          'endpoint_state': None})
        slot['declared'] += 1
        if status == PLACEMENT_EXACT:
            slot['exact'] += 1
        elif status == PLACEMENT_ALIAS:
            slot['alias'] += 1
        elif status == PLACEMENT_HARD_MISSING:
            slot['missing'] += 1
        elif status == PLACEMENT_NOT_LOADED_UNREACHABLE:
            # ⚠⚠ **「装了没加载」但按需加载走不通** ⇒ 不是缺口，是**矛盾**
            slot['not_loaded_unreachable'] += 1
        elif status in (PLACEMENT_NOT_LOADED, PLACEMENT_NOT_LOADED_MAYBE):
            slot['not_loaded'] += 1
        elif status in PLACEMENT_GAPS:
            slot['unverifiable'] += 1
        if ep is not None:
            slot['endpoint_state'] = ep.get('state')
            slot['endpoint_models'] = ep.get('models')
            if ep.get('inventory_state') == 'READ':
                slot['endpoint_inventory'] = len(ep.get('inventory') or [])

    # ── 汇总 ───────────────────────────────────────────────────────
    out['items'] = items
    out['total'] = len(items)
    out['exact'] = out['by_status'].get(PLACEMENT_EXACT, 0)
    out['alias'] = out['by_status'].get(PLACEMENT_ALIAS, 0)
    out['hard_missing'] = out['by_status'].get(PLACEMENT_HARD_MISSING, 0)
    out['not_loaded'] = out['by_status'].get(PLACEMENT_NOT_LOADED, 0)
    out['not_loaded_maybe'] = out['by_status'].get(PLACEMENT_NOT_LOADED_MAYBE, 0)
    out['not_loaded_unreachable'] = out['by_status'].get(
        PLACEMENT_NOT_LOADED_UNREACHABLE, 0)
    out['contradictions'] = sum(out['by_status'].get(k, 0)
                                 for k in PLACEMENT_CONTRADICTIONS)
    out['gaps'] = sum(out['by_status'].get(k, 0) for k in PLACEMENT_GAPS)
    out['unverifiable'] = sum(out['by_status'].get(k, 0) for k in
                              (PLACEMENT_NO_BACKEND_MODEL, PLACEMENT_UNREADABLE,
                               PLACEMENT_NOT_PROBED))
    judged = out['total'] - out['unverifiable']
    if judged:
        out['served_rate'] = round(out['exact'] / float(judged), 4)
        # ⚠⚠ **分子里必须剔掉「按需加载走不通」那批**（§5.48）——
        #   它们**装好了却永远用不上** ⇒ 算进「可用率」就是**把假的算成真的**。
        out['available_rate'] = round(
            (out['exact'] + out['alias'] + out['not_loaded']) / float(judged), 4)
        # ⚠⚠⚠⚠ **§5.72：再剔掉「挂错机器」那批**（第四类盲区 `WRONG_TARGET`）——
        #   **连上了，但不是那个东西** ⇒ 算进「可用率」**同样是假的**
        #   （mini 实测：端点层 76.2% 好看、严格口径 **28.6%**）。
        #   ⇒ ⇒ **两个口径必须并排报**（§0.1 的「必须分层报」纪律）：
        #     `available_rate`（端点层口径）· `available_rate_strict`（加上「是对的那台机器」）。
        #   ⚠⚠⚠⚠ **本机身份不可判 ⇒ 严格口径本身就不可判** ——
        #     MBP 实测：它的本机节点**只用回环地址声明** ⇒ **认不出本机**
        #     ⇒ ⇒ **一条 `WRONG_TARGET` 都判不出来** ⇒ ⇒ **此时「严格口径 == 端点口径」
        #     不是「严格口径没问题」，而是「严格口径没判过」** ⇒ ⇒ **必须报 `None`（不可判）**
        #     ⇒ **报成同一个数就是过度声称**（推广规则第六十三版：读不到 ≠ 没问题）。
        #   ⚠⚠ **分母与分子必须同口径** —— `wrong_target` 是**全部落点**上的计数，
        #   而分子只统计**可判**（`judged`）的那些 ⇒ ⇒ **必须只扣落在 `judged` 里的那批**，
        #   否则「不可判的那批」会把「可判的那些」的分子扣成负数 ⇒ **口径串了**。
        unverifiable_statuses = (PLACEMENT_NO_BACKEND_MODEL, PLACEMENT_UNREADABLE,
                                 PLACEMENT_NOT_PROBED)
        strict_bad = sum(
            1 for i in items
            if i.get('wrong_target') and i['status'] not in unverifiable_statuses)
        out['wrong_target_judged'] = strict_bad
        if self_node_id is None:
            out['available_rate_strict'] = None
            out['available_rate_strict_detail'] = (
                '**本机身份不可判** ⇒ 判不出「挂错机器」⇒ **严格口径不可判**，'
                '不是「严格口径没问题」')
        else:
            out['available_rate_strict'] = round(
                max(0, out['exact'] + out['alias'] + out['not_loaded'] - strict_bad)
                / float(judged), 4)
            out['available_rate_strict_detail'] = (
                '本机节点＝**%s** ⇒ 挂错机器的 %d 条已从分子里剔掉'
                % (self_node_id, strict_bad))
    out['wrong_target'] = out.get('wrong_target', 0)
    out['wrong_target_examples'] = out.get('wrong_target_examples', [])
    # ⚠ **本机身份不可判时，`WRONG_TARGET` 一条都不许报** ——
    #   「认不出本机」⇒ 「挂错机器」**判不出来** ⇒ 报出来就是**假红**。
    #   ⇒ 而「认不出」本身**要报**（读不到 ≠ 没问题）⇒ 落在 `local_identity` 里。
    out['per_backend'] = per_backend
    out['missing_examples'] = [i for i in items
                               if i['status'] == PLACEMENT_HARD_MISSING][:12]
    out['unreachable_examples'] = [
        i for i in items
        if i['status'] == PLACEMENT_NOT_LOADED_UNREACHABLE][:12]

    # ── 反向缺口：**端点上有货，但路由表里没有落点** ────────────────
    referenced = {}
    for pl in details:
        base = _norm_url(pl.get('base_url'))
        names = referenced.setdefault(base, set())
        for n in (pl.get('backend_model_id'), pl.get('model_id')):
            if n:
                names.add(n)
    extra_pairs = []
    distinct = set()
    for e in endpoints or []:
        if e.get('state') != 'READ':
            continue
        u = _norm_url(e.get('url'))
        refs = referenced.get(u, set())
        for m in e.get('model_ids') or []:
            if m not in refs:
                extra_pairs.append({'url': u, 'model_id': m})
                distinct.add(m)
    out['unrouted_inventory'] = {
        'count': len(extra_pairs), 'distinct_names': len(distinct),
        'examples': extra_pairs[:12]}

    if out['contradictions']:
        out['verdict'] = 'DRIFT'
        # ⚠⚠ **两类矛盾必须分开说**（§5.48）——
        #   ① 「压根没有」＝ 端点与库存里都没有；
        #   ② 「装好了却用不上」＝ 库存里有，但**按需加载走不通**（无控制通道）。
        #   ⇒ 处置方向不同：① 装模型 / 改路由；② **给该后端补控制通道**（或换适配器）。
        bits = []
        if out['hard_missing']:
            bits.append('**%d 条压根没有**（端点与库存里都没有）'
                        % out['hard_missing'])
        if out['not_loaded_unreachable']:
            bits.append('**%d 条装好了却用不上**（库存里有，但该后端'
                        '**按需加载走不通** ⇒ 无控制通道）'
                        % out['not_loaded_unreachable'])
        extra = out['contradictions'] - out['hard_missing'] \
            - out['not_loaded_unreachable']
        if extra:
            bits.append('%d 条其它矛盾' % extra)
        out['detail'] = ('；'.join(bits) + ' —— **不可能靠「加载一下」救回来**')
    elif judged:
        out['verdict'] = 'OK'
        out['detail'] = ('%d 条可判落点没有硬矛盾（当前可服务 %d，'
                         '装了没加载 %d）' % (judged, out['exact'],
                                             out['not_loaded']))
    else:
        out['verdict'] = 'UNDECIDED'
        out['detail'] = ('没有一条落点可判（端点未测 / 读不到）'
                         ' ⇒ **不可判**，不是「全部存在」')
    return out


def config_drift(local, peer, registry):
    """**声明与实测**自相矛盾（CI 门禁能判的那一类）。

    只判「声明自相矛盾」，**不判「文档写的部署状态对不对」**——
    后者是 §4.1 的**结论**，判红就是假红。
    """
    drift = []
    for label, rec in (('local', local), ('peer', peer)):
        if not rec:
            continue
        host = rec.get('host')
        launchd = rec.get('launchd') or {}
        guard = rec.get('guard') or {}
        mode = rec.get('omlx_mode') or {}
        if launchd.get('state') == 'READ' and mode.get('declared') is not None \
                and mode.get('actual') is not None \
                and mode.get('declared') != mode.get('actual'):
            drift.append({'kind': 'omlx_mode_mismatch', 'host': host,
                          'detail': 'plist 声明 %s vs 进程 env %s'
                                    % (mode.get('declared'), mode.get('actual'))})
        if guard.get('state') == 'READ' and guard.get('hardcoded_key'):
            drift.append({'kind': 'hardcoded_api_key', 'host': host,
                          'detail': 'guard 脚本里**硬写了** API key'})
        procs = rec.get('gateway_processes') or []
        if procs:
            ports = set()
            for p in procs:
                ports.update(p.get('listen_ports') or [])
            non_loopback = any(p.get('listen_ports') for p in procs)
            kf = (rec.get('key_fingerprints') or {}).get('process_env') or {}
            if non_loopback and kf.get('state') != 'READ':
                drift.append({'kind': 'listening_without_key', 'host': host,
                              'detail': '网关在监听 %s，但**读不到 key**'
                                        % sorted(ports)})
    return drift


# ── 汇总 ───────────────────────────────────────────────────────────

def audit(root, mode=DEFAULT_MODE, peer=None, timeout=120, plan_path=None,
          scan_timeout=45):
    local = collect_host(None, timeout)
    peer_rec = None
    if peer:
        peer_rec = collect_host(peer, timeout)

    registry = load_port_registry(root)
    local_data = (local.get('data') or {})
    peer_data = (peer_rec.get('data') or {}) if peer_rec else None

    keys = compare_keys(local_data, peer_data) if peer_data else {
        'verdict': 'UNDECIDED', 'local_fingerprint': key_fingerprint_of(local_data),
        'peer_fingerprint': None,
        'detail': '**没测对机** ⇒ 无法判定是否共用（读不到 ≠ 不共用）'}

    # 路由表在**跑 omlxc 的那台**（MBP）—— 先读对机，读不到再读本机
    peer_route = read_route_table(ssh_alias=peer) if peer else \
        {'state': 'UNREADABLE', 'detail': '没测对机'}
    local_route = read_route_table()
    # ⚠⚠⚠ **§5.72：必须记住「路由表是从哪儿读到的」** ——
    #   回环端点**必须在「读到路由表的那台机器」上测**（§5.15 第十六例：
    #   「同一个探针换位置就是换读数」）。
    #   ⇒ 路由表是**从对机读的** ⇒ 经对机 SSH 测；
    #   ⇒ 路由表是**本机读的** ⇒ **本机直接测**。
    # ⚠⚠⚠⚠ **原来的代码在这里是错的**（§5.72 实测逮到）：
    #   它**不管路由表从哪儿读的**，一律 `probe_endpoints(loopback, route_host)`
    #   ⇒ 而**本机路径的 `route_host` 是 `socket.gethostname()`（不是 SSH 别名！）**
    #   ⇒ ⇒ `ssh Mac-mini` ⇒ **「Host key verification failed.」**
    #   （known_hosts 是**按 IP** 记的，不记主机名）
    #   ⇒ ⇒ **整批回环端点静默变成 `ENDPOINT_UNREADABLE`**
    #   ⇒ ⇒ **22 条落点变成「不可判」**（mini 实测）—— **而且不报错、不判红**。
    #   ⇒ ⇒ 而在 MBP 上**碰巧是对的**（MBP 的 hostname 恰好也叫 `mbp` == 别名）
    #   ⇒ ⇒ **同一个探针换台机器就是换读数** ⇒ **§5.15 第十六例原地复发**。
    route_via_peer = False
    if peer_route.get('state') == 'READ':
        route, route_host = peer_route, peer_rec.get('host') if peer_rec else peer
        route = dict(route)
        route['host'] = route_host
        route_via_peer = True
    elif local_route.get('state') == 'READ':
        route, route_host = local_route, local.get('host')
    else:
        # 两侧都没读到 ⇒ **如实报「读不到」**，并带上各自的状态
        route = {'state': 'UNREADABLE',
                 'detail': '本机 %s / 对机 %s' % (local_route.get('state'),
                                                 peer_route.get('state'))}
        route_host = peer_rec.get('host') if peer_rec else local.get('host')

    endpoints = []
    if mode == 'fleet':
        loopback, remote = [], []
        for url in route.get('backend_endpoints') or []:
            host = url.split('://')[-1].split(':')[0]
            (loopback if host in ('127.0.0.1', 'localhost', '::1')
             else remote).append(url)
        # loopback 端点**必须在路由表所在宿主上测**，否则量的是本机
        # ⚠⚠⚠ **§5.72**：回环端点必须在**「读到路由表的那台机器」**上测 ——
        #   对机读的 ⇒ 经对机 SSH 测；本机读的 ⇒ **本机直接测**
        #   ⇒ **不许 SSH 到 `route_host`**（那是 hostname，不是 SSH 别名
        #   ⇒  ⇒「Host key verification failed」⇒ **整批回环端点静默丢失**）。
        endpoints.extend(probe_endpoints(
            loopback, route_host if route_via_peer else None))
        endpoints.extend(probe_endpoints(remote))
        for e in endpoints:
            # ⚠⚠⚠ **§5.62 订正**：这个键此前装的是**路由表宿主的 host 名**
            #   ⇒ 键名与值语义不符 ⇒ 这里改回本义（**测量时刻**），
            #   「这条端点是在**哪台机器**上测的」归 `measured_on_host`。
            e['measured_from'] = measured_from()
            e['measured_on_host'] = (route_host if e.get('url') in loopback
                                     else 'local')
    ambiguity = endpoint_ambiguity(endpoints)
    placements = verify_placements(route, endpoints)

    # 模型归属层（§5.50）—— 落点引用的模型**实物在哪台机器、文件在不在**
    # ⚠ **只报告、不拦** ⇒ 不进 `drift` ⇒ **不改任何退出码**。
    # ⚠ **必须对机** ⇒ 没有对机就是「不可判」，不是「没有模型」。
    model_ownership = (read_model_ownership(peer, scan_timeout=scan_timeout)
                      if peer else {
        'state': 'UNDECIDED',
        'detail': '没测对机 ⇒ 模型归属**不可判**（且本机的 `lms` 会跨机命中别的机器）'})
    ownership_audit = audit_model_ownership(route, model_ownership)

    # ── 上下文承诺层（§5.73）──────────────────────────────────────
    # ⚠⚠⚠ **这一层回答的是「承诺 = 实到」在**三条**后端路径上成不成立** ——
    #   §5.70 只修好了 `lm_studio` 一条；`ollama` 与 `omlx_app` 两条
    #   **客户端根本控制不了上下文** ⇒ 承诺与实到之间**没有契约**。
    # ⚠ **归位**（§5.72）：必须在「读到路由表的那台机器」上跑 ——
    #   对机路由表 ⇒ 经对机 SSH（**用别名**，不用 hostname）；
    #   本机路由表 ⇒ 本机直接跑。
    # ⚠ **只报告、不拦** ⇒ 不进 `drift` ⇒ **不改任何退出码**。
    context_raw = probe_context(
        ssh_alias=peer if (peer and route_via_peer) else None)
    context = summarize_context_promise(context_raw)

    drift = config_drift(local_data, peer_data, registry)

    # 路由名字对账（§5.42）—— presets/fallbacks 引用的名字必须在 models 里
    route_names = audit_route_names(route)
    # ⚠⚠⚥ **死配置里的悬空引用不进 `config_drift`（门禁面）** ——
    #   ⚠ §5.45 查实 `policies` 整块**无运行时消费方** ⇒ ⇒ 这些名字从不被解析
    #   ⇒ ⇒ **不影响任何运行时行为** ⇒ ⇒ 判红是**假红**（⚠ 假红会淹没真红 · 推广规则第七十五版）。
    #   ⚠⚠⚥ **但仍要照实报**（⚠ 落在 `dead_config_drift`）⇒ ⇒ **不是「没这回事」**。
    #   ⚠ 这是 `#40` 的决议：⚠ 2026-11-13 用户点头 ⇒ 「死配置里的假红」不再判红。
    _route_drift = route_names.get('drift') or []
    dead_config_drift = [d for d in _route_drift if d.get('dead_config')]
    drift.extend(d for d in _route_drift if not d.get('dead_config'))

    # 端到端请求成功率（§5.42）—— 只读 omlxc 的请求账
    request_metrics = (read_request_metrics(peer) if peer
                       else {'state': 'UNDECIDED',
                             'detail': '没测对机 ⇒ 请求成功率**不可判**'})

    # 可路由模型数（§5.43）—— omlxcd 自己的模型清单（**只读 GET**）
    # ⚠ 路由表在**跑 omlxc 的那台**：对机读到了路由表就问对机，
    #   本机读到了路由表（本机就是那台）就问本机，两边都没有 ⇒ **不可判**。
    if peer:
        model_availability = read_model_availability(peer)
    elif route.get('state') == 'READ':
        model_availability = read_model_availability(None)
    else:
        model_availability = {'state': 'UNDECIDED',
                              'detail': '没读到路由表 ⇒ 可路由模型数**不可判**'}
    # ⚠ **不并入 config_drift** —— 这是**运行时可用性**，不是配置漂移
    #   （并进去会把「内存紧张」误报成「配置写错了」）⇒ 只报告、不拦（§4.9）。

    # 后端版本 vs 适配器兼容上界（§5.44）—— **越界 ⇒ 整个后端静默判死**
    version_compat = (read_version_compat(peer) if peer
                      else {'state': 'UNDECIDED',
                            'detail': '没测对机 ⇒ 版本兼容性**不可判**'})
    # ⚠ **这一条要并入 config_drift** —— 它是**声明（兼容上界）与实测（应用版本）
    #   自相矛盾**，后果是**整个后端被判不可用**，而端到端仍然 100% 成功
    #   ⇒ 属于「静默零比红更危险」那一类 ⇒ 必须红。
    #   沿用既有退出码 2（§4.9：不加新退出码）。
    if version_compat.get('verdict') == 'OUT_OF_BOUNDS':
        drift.append({
            'kind': 'backend_version_out_of_bounds',
            'host': route_host,
            'detail': version_compat.get('detail'),
        })

    # ── 权重存储依赖层（§5.78）────────────────────────────────────
    # ⚠⚠⚠ **这一层回答的是事故链里那一环**：**卷挂 ⇒ 权重读不到 ⇒ 后端判死
    #   ⇒ 只有一条落点的模型 100% 不可用**（§5.77 实测：App 的 12 个模型
    #   的权重软链**全部指向 `/Volumes/Model/LMStudio/**`** ⇒ 整个本地对话能力
    #   挂在一个外置盘上 ⇒ 而**没有任何一层在核这件事**）。
    # ⚠ **只报、不拦**（§4.9）：这是运行时状态，不是配置漂移。
    # ⚠ **归位（§5.72）**：权重在**跑 omlxcd 的那台** ⇒
    #   **路由表是对机读的 ⇒ 就对机测**；本机读的 ⇒ 本机测。
    if route_via_peer and peer:
        storage_raw = probe_storage(peer)
    elif route.get('state') == 'READ':
        storage_raw = probe_storage(None)
    else:
        storage_raw = {'state': 'UNDECIDED',
                       'detail': '没读到路由表 ⇒ 权重存储依赖**不可判**'}
    storage = summarize_storage_dependency(storage_raw, route)
    # ⚠⚠⚠⚠⚠ **§5.80 第 13 面：部署漂移**（已装运行时 vs 上游）
    #   ⇒ ⇒ **同一批远端读取里带回来**（不额外开一次远端调用）
    #   ⇒ ⇒ **判据是「逐特征」，不是「拿单个文件 diff 定位整版」**（§5.80 ① 的教训）
    deploy_drift = summarize_deploy_drift(
        (storage_raw or {}).get('deploy_features')
        if isinstance(storage_raw, dict) else None)

    # ⚠⚠⚠⚠⚠ **§5.82 第 14 面：本机读数 vs 方案声明**
    #   ⇒ ⇒ **只比【同一台机】的声明**（别台的 ⇒ 不可判，不判红）
    #   ⇒ ⇒ ⚠ **判红只发生在「同机、声明 vs 实测不一致」**
    #   ⇒ ⇒ ⚠⚠ **前提：路由表必须是【本机】读的**（fleet 模式下它是对机读的
    #   ⇒ ⇒ **那台机的声明该在那台机上核** ⇒ ⇒ 本机不可判）
    if plan_path is None:
        plan_path = os.path.join(root, PLAN_DOC_REL)
    try:
        from _provenance import machine_node      # §5.62 的机器区分位
        _node = machine_node()
    except Exception:
        _node = None
    declared = _declared_vs_measured(
        route, plan_path=plan_path, node=_node,
        route_is_local=(route_host == local.get('host')),
        # ⚠⚠⚠⚠⚠ **§5.83：把同一个探针的另外两个段也接上**
        #   ⇒ ⇒ 「部署漂移」与「权重可用性/取证痕迹」两行有了可重跑锚点
        sections={'deploy_drift': deploy_drift,
                  'storage_dependency': storage})

    # 后端探活健康（§5.45）—— **谁被判死了、因为什么**
    # ⚠ **只报、不拦**：这是**运行时**状态，不是配置漂移（同第 6 层的归属，§4.9）。
    diagnostics = (read_backend_diagnostics(peer) if peer
                   else {'state': 'UNDECIDED',
                         'detail': '没测对机 ⇒ 后端探活健康**不可判**'})

    # ── 失败 → 后端归因（§5.77）────────────────────────────────────
    # ⚠⚠⚠ **为什么必须接上这一段**：§5.77 实测（MBP）——
    #   一次**后端级**判死（版本上界）会**同时打死那个后端上的全部落点**，
    #   但请求账里**只看得到一条**（被请求的那个模型的落点）⇒ ⇒ **爆炸半径不可见**。
    #   ⇒ 这一层把「落点 → 后端」接上，并做**「声明 vs 执行」对账**：
    #   **所有落点都不可路由、而端点其实活着** ⇒ **不是模型不在，是整个后端被判死了**。
    # ⚠ **只报、不拦**（§4.9）：这是运行时状态，不是配置漂移。
    backend_endpoint_states = {}
    for b in route.get('backend_list') or []:
        bid = b.get('id')
        url = (b.get('base_url') or '').rstrip('/')
        if not bid or not url:
            continue
        for e in endpoints or []:
            if (e.get('url') or '').rstrip('/') == url:
                backend_endpoint_states[bid] = e.get('state')
                break
    failure_backends = attribute_failures_to_backends(
        request_metrics.get('failure_facts'),
        placement_backends=model_availability.get('placement_backends'),
        backend_state=model_availability.get('per_backend'),
        endpoint_states=backend_endpoint_states)

    # 端口归属（§5.41）—— **离线可判**（锚点表 + 端口登记都在本仓）
    anchors = load_anchor_index(root)
    attribution = attribute_ports(registry.get('all_ports') or [],
                                   anchors.get('by_asset') or {})
    drift.extend(attribution['drift'])

    out = {
        'generated_at': _now(),
        'root': root,
        'mode': mode,
        'peer': peer,
        'local_collect': local,
        'peer_collect': peer_rec,
        'registry': registry,
        'route_table_host': route_host,
        'endpoints': endpoints,
        'summary': {
            'local_measured': bool(local.get('measured')),
            'peer_measured': bool(peer_rec and peer_rec.get('measured')),
            'gateway_processes': len(local_data.get('gateway_processes') or []),
            'peer_gateway_processes': len((peer_data or {}).get('gateway_processes') or []),
            'key_verdict': keys.get('verdict'),
            'key_shared': keys.get('verdict') == 'SHARED',
            'route_table_state': route.get('state'),
            'route_models': route.get('models'),
            'route_placements': route.get('placements'),
            'route_backends': route.get('backends'),
            'multi_placement_models': route.get('multi_placement_count'),
            'endpoints_read': ambiguity['endpoints_read'],
            'shared_model_names': ambiguity['shared_model_names'],
            'distinct_model_names': ambiguity['distinct_model_names'],
            'registry_ports': len(registry.get('ports') or []),
            'registry_ports_total': len(registry.get('all_ports') or []),
            'config_drift': len(drift),
            # ⚠⚠⚥ **死配置里的悬空引用单独计数**（⚠ **不在 `config_drift` 里** ⇒ ⇒ 不改退出码）
            'dead_config_drift': len(dead_config_drift),
            'anchor_state': anchors.get('state'),
            'anchor_machines': anchors.get('count'),
            'ports_attributed': attribution.get('attributed'),
            'ports_unverifiable': attribution.get('unverifiable'),
            'ports_forwarded': attribution.get('forwarded'),
            'service_multi_instance': attribution.get('multi_instance_count'),
            'route_name_verdict': route_names.get('verdict'),
            'route_names_referenced': len(route_names.get('referenced') or []),
            'route_names_missing': len(route_names.get('missing') or []),
            # ⚠⚠ **真红 vs 死配置里的假红**（§5.49）—— 分开报，假红才不淹没真红。
            'route_names_missing_dead_config': route_names.get(
                'dead_config_missing'),
            'route_names_missing_live': route_names.get('live_missing'),
            'requests_state': request_metrics.get('state'),
            'requests_24h': request_metrics.get('window_total'),
            'requests_24h_ok': request_metrics.get('window_success'),
            'requests_24h_rate': request_metrics.get('window_rate'),
            'requests_rolling_24h': request_metrics.get('rolling_24h_total'),
            'requests_rolling_24h_ok': request_metrics.get('rolling_24h_success'),
            'requests_rolling_24h_rate': request_metrics.get('rolling_24h_rate'),
            # ⚠⚠⚠ **§5.75**：窗口**被污染**了吗？失败**可归因**吗？——
            #   这两个是「这个数能不能当现状看」的前置条件（只报告、不拦）。
            'requests_window_contaminated': request_metrics.get('window_contaminated'),
            'requests_incident_segments': len(request_metrics.get('incident_segments') or []),
            'requests_recent_6h_rate': request_metrics.get('recent_6h_rate'),
            'requests_attributable': request_metrics.get('attributable'),
            'requests_last_success': request_metrics.get('last_success'),
            'routable_state': model_availability.get('state'),
            'routable_total': model_availability.get('total'),
            'routable_count': model_availability.get('routable'),
            'routable_loaded_but_unavailable': model_availability.get(
                'loaded_but_unavailable'),
            'compat_state': version_compat.get('state'),
            'compat_verdict': version_compat.get('verdict'),
            'compat_app_version': (version_compat.get('app_version')
                                   and fmt_version(
                                       version_compat.get('app_version'))),
            'compat_max_version': (version_compat.get('max_version')
                                   and fmt_version(
                                       version_compat.get('max_version'))),
            'diag_state': diagnostics.get('state'),
            'diag_killed_backends': diagnostics.get('killed_backends'),
            'diag_degraded_models': diagnostics.get('degraded_models'),
            # ⚠⚠⚠ **§5.78：权重存储依赖**
            'storage_state': storage.get('state'),
            'storage_verdict': storage.get('verdict'),
            'storage_external_volumes': storage.get('external_volumes'),
            'storage_models_on_external': len(storage.get(
                'models_on_external_volume') or []),
            'storage_unreadable_volumes': storage.get('unreadable_volumes'),
            'storage_missing_volumes': storage.get('missing_volumes'),
            'storage_single_point_failures': storage.get(
                'single_point_failures'),
            'storage_farm_broken': len(storage.get('repo_farm_broken') or []),
            'storage_farm_unresolved': len(storage.get(
                'repo_farm_unresolved') or []),
            'storage_farm_links': storage.get('repo_farm_links'),
            # ⚠⚠⚠ **§5.77：失败 → 后端归因**（爆炸半径 + 声明 vs 执行对账）
            'failure_backend_verdict': failure_backends.get('verdict'),
            'failure_backends': len(failure_backends.get(
                'failure_by_backend') or {}),
            'failure_backend_top': (failure_backends.get(
                'backends_killing_failures') or [])[:5],
            'failure_blast_radius': failure_backends.get('blast_radius'),
            'dead_backends_with_live_endpoint': failure_backends.get(
                'dead_backends_with_live_endpoint'),
            # ⚠⚠⚠ **§5.77 订正**：可审计性看的是「**分不出来的失败**」，
            #   不是「**点不出名字的失败**」（分类判据不需要 `requested_model`）。
            'requests_unclassifiable_failures': request_metrics.get(
                'unclassifiable_failures'),
            'requests_business_rate_auditable': request_metrics.get(
                'business_rate_auditable'),
            'placement_verdict': placements.get('verdict'),
            'placement_total': placements.get('total'),
            'placement_exact': placements.get('exact'),
            'placement_hard_missing': placements.get('hard_missing'),
            'placement_not_loaded': placements.get('not_loaded'),
            # ⚠⚠ **「装好了却永远用不上」**（§5.48）—— 库存里有，但该后端
            #   **按需加载走不通** ⇒ 它不是缺口，是**矛盾** ⇒ 不许算进可用率。
            'placement_not_loaded_unreachable': placements.get(
                'not_loaded_unreachable'),
            # ⚠⚠ **模型归属层（§5.50 · §5.65 语义纠正）** —— 桶分开报
            # ⚠ **桶名改了**：`PHANTOM`/`ABSENT` 说的是「索引层面没有」，
            #   而**不是**「实物层面没有」⇒ 改名以免继续被读成后者。
            'model_ownership_total': ownership_audit.get('total'),
            'model_ownership_local_present': (
                (ownership_audit.get('by_bucket') or {}).get('LOCAL_PRESENT')),
            'model_ownership_remote_only': (
                (ownership_audit.get('by_bucket') or {}).get('REMOTE_ONLY')),
            'model_ownership_index_stale': (
                (ownership_audit.get('by_bucket') or {}).get('INDEX_STALE')),
            'model_ownership_not_indexed': (
                (ownership_audit.get('by_bucket') or {}).get('NOT_INDEXED')),
            # ⚠⚠⚠ **「索引指不到、但文件系统上有候选」的条数**（§5.65）——
            #   这是**实物在不在的下界**（候选级别），**不是判定**。
            'model_ownership_candidate_matched': (
                ownership_audit.get('candidate_matched')),
            'model_ownership_candidate_ambiguous': (
                ownership_audit.get('candidate_ambiguous')),
            'model_ownership_candidate_shared_paths': (
                ownership_audit.get('candidate_shared_paths')),
            'model_ownership_fs_inventory_count': (
                ownership_audit.get('fs_inventory_count')),
            'placement_unverifiable': placements.get('unverifiable'),
            'placement_served_rate': placements.get('served_rate'),
            'placement_available_rate': placements.get('available_rate'),
            # ⚠⚠⚠⚠ **§5.72：第四类盲区 `WRONG_TARGET`** —— 「连上了，但不是那个东西」。
            #   ⇒ `available_rate` 是**端点层口径**（模型在不在那个端点）；
            #   ⇒ `available_rate_strict` 是**加上「而且是对的那台机器」**的口径。
            #   ⚠ **本机身份不可判 ⇒ 这两个数只报端点层的**（不许拿猜的当判定）。
            'placement_wrong_target': placements.get('wrong_target'),
            'placement_wrong_target_judged': placements.get('wrong_target_judged'),
            # ⚠⚠⚠ **上下文承诺层（§5.73）** —— 「承诺」与「实到」对不对得上
            #   ⚠ **「没判过」≠「没问题」** ⇒ `undecidable` 与
            #   `not_controllable` **是两个不同的数**（推广规则第一百六十二版）
            'context_promise_verdict': context.get('verdict'),
            'context_promise_total': context.get('total'),
            'context_promise_matched': context.get('matched'),
            'context_promise_over': context.get('promise_over'),
            'context_promise_under': context.get('promise_under'),
            'context_not_controllable': context.get('not_controllable'),
            'context_undecidable': context.get('undecidable'),
            'context_default_limit': context.get('default_context_limit'),
            'context_client_controls': {
                k: v.get('client_controls_context')
                for k, v in (context.get('adapters') or {}).items()},
            'context_guard_accounts': context.get('guard_accounts_for_context'),
            'context_ollama_server_default': (
                (context.get('ollama_server_default') or {}).get('value')),
            'placement_available_rate_strict': placements.get(
                'available_rate_strict'),
            'placement_local_identity_state': (
                (placements.get('local_identity') or {}).get('state')),
            'placement_self_node_id': (
                (placements.get('local_identity') or {}).get('self_node_id')),
            'unrouted_inventory_count': (placements.get('unrouted_inventory')
                                         or {}).get('count'),
        },
        'keys': keys,
        'route_table': route,
        'endpoint_ambiguity': ambiguity,
        'placement_verification': placements,
        # ⚠⚠ **模型归属层（§5.50）** —— 落点引用的模型**实物在哪台机器、文件在不在**
        #   ⇒ **只报告、不拦**（不进 `drift` ⇒ **不改任何退出码**）
        'model_ownership': ownership_audit,
        # ⚠⚠⚠ **上下文承诺层（§5.73）** —— 「承诺」与「实到」在三条后端路径上对不对得上
        #   ⇒ **只报告、不拦**（不进 `drift` ⇒ **不改任何退出码**）
        'context_promise': context,
        'config_drift': drift,
        # ⚠⚠⚥ **死配置里的悬空引用（⚠ §5.45 实测 `policies` 无运行时消费方 ⇒ 不判红）**
        #   ⚠ **但仍要照实报** ⇒ ⇒ 单独落一份 ⇒ ⇒ 机器读得到、**不进 `config_drift`** ⇒ ⇒ 不改退出码
        'dead_config_drift': dead_config_drift,
        'port_attribution': attribution,
        'route_name_audit': route_names,
        'request_metrics': request_metrics,
        'model_availability': model_availability,
        'version_compat': version_compat,
        'backend_diagnostics': diagnostics,
        # ⚠⚠⚠ **§5.78：权重存储依赖**（卷 + 可读性 + 单点故障）
        'storage_dependency': storage,
        # ⚠⚠⚠⚠⚠ **§5.80：部署漂移**（已装运行时 vs 上游的特征集）
        'deploy_drift': deploy_drift,
        # ⚠⚠⚠ **§5.82：第 14 面（本机读数 vs 方案声明）**
        'declared_vs_measured': declared,
        # ⚠⚠⚠ **§5.77：失败 → 后端归因**（爆炸半径 + 「声明 vs 执行」对账）
        'failure_backends': failure_backends,
        'anchor_index': {'state': anchors.get('state'),
                         'count': anchors.get('count'),
                         'source': anchors.get('source'),
                         'error': anchors.get('error')},
    }
    out['summary']['route_ambiguous'] = bool(route.get('multi_placement_count'))
    return out


def render(data):
    s = data['summary']
    lines = []
    lines.append('模型/网关层现状（只读 · %s）—— §4.1 的第一个读数'
                 % ('离线声明对账' if data['mode'] == 'offline' else '端点实测'))
    local = data['local_collect'].get('data') or {}
    peer = (data['peer_collect'] or {}).get('data') or {}
    lines.append(f"  本机网关进程: {s['gateway_processes']} 个"
                 f"  对机: {s['peer_gateway_processes']} 个"
                 f"（对机{'已测' if s['peer_measured'] else '**未测**'}）")
    launchd = local.get('launchd') or {}
    guard = local.get('guard') or {}
    mode = local.get('omlx_mode') or {}
    if not data['local_collect'].get('measured'):
        lines.append(f"  ⚠ 本机采集**失败**：{data['local_collect'].get('error')}")
    if data.get('peer_collect') and not data['peer_collect'].get('measured'):
        lines.append(f"  ⚠ 对机采集**失败**：{data['peer_collect'].get('error')}")
    if launchd.get('state') == 'READ':
        lines.append(f"  launchd: {launchd.get('label')}"
                     f"  程序 {launchd.get('program_arguments')}")
    else:
        lines.append(f"  launchd: **{launchd.get('state')}**（读不到 ≠ 不存在）")
    if guard.get('state') == 'READ':
        lines.append(f"  guard: 硬写 key = {guard.get('hardcoded_key')}"
                     f"  走 Keychain = {guard.get('keychain_backed')}"
                     f"  service={guard.get('keychain_services')}")
    lines.append(f"  OMLXC 模式: 声明 {mode.get('declared')} / 实测 {mode.get('actual')}")
    keys = data['keys']
    lines.append(f"  key 判定: **{keys.get('verdict')}** —— {keys.get('detail')}")
    if keys.get('local_fingerprint'):
        lines.append(f"    本机指纹 {keys['local_fingerprint']}"
                     f"  对机指纹 {keys.get('peer_fingerprint') or '—'}")
    route = data['route_table']
    lines.append(f"  路由表（{data['route_table_host']}）: 状态 **{route.get('state')}**")
    if route.get('state') == 'READ':
        lines.append(f"    模型 {route.get('models')} · 落点 {route.get('placements')}"
                     f" · 后端 {route.get('backends')}")
        for b in (route.get('backend_list') or []):
            lines.append(f"      · {b.get('node_id')} → {b.get('base_url')}")
        for k, v in sorted((route.get('placements_per_backend') or {}).items(),
                           key=lambda kv: -kv[1]):
            lines.append(f"      {v:3d}  {k}")
        if route.get('multi_placement_count'):
            lines.append(f"    ⚠ **{route['multi_placement_count']} 个模型有多个落点**"
                         f" —— 同一个模型名会落到不同物理机")
            for m, bs in sorted((route.get('multi_placement_models') or {}).items())[:6]:
                lines.append(f"      · {m} → {bs}")
    amb = data['endpoint_ambiguity']
    rn = data.get('route_name_audit') or {}
    lines.append(f"  路由名字对账（§5.42）: 判定 **{rn.get('verdict')}** —— "
                 f"{rn.get('detail')}"
                 + (f"　引用 {s.get('route_names_referenced')} 条，"
                    f"**缺 {s.get('route_names_missing')} 条**"
                    if rn.get('verdict') == 'DRIFT' else ''))
    # ⚠⚠ **「真红」与「死配置里的假红」必须分开报**（§5.49）——
    #   假红会淹没真红（推广规则第七十五版）。
    if rn.get('verdict') == 'DRIFT':
        lines.append(f"    ⚠⚠ **其中死配置里的悬空引用 {rn.get('dead_config_missing')} 条**"
                     f"（`policies` 无运行时消费方 ⇒ **不影响任何运行时行为**）"
                     f" · **真红 {rn.get('live_missing')} 条**")
        # ⚠⚠⚥ **「判定 DRIFT」说的是【声明与实物不一致】**（⚠ 事实）
        #   ⇒ ⇒ 而**门禁面只看真红**（⚠ `#40` 决议 · 2026-11-13 用户点头）
        #   ⇒ ⇒ 这两句话**不矛盾**，⚠ 但必须写清楚 ⇒ ⇒ 否则读者会以为门禁漏了。
        if not rn.get('live_missing'):
            lines.append("    ⚠ **真红 0 条 ⇒ 不进门禁面**"
                         "（⚠ 死配置里的悬空引用落在 `dead_config_drift` · "
                         "⚠ **仍照实报** · ⚠ `#40` 决议 2026-11-13）")
    for d in (rn.get('drift') or [])[:6]:
        lines.append(f"    ⚠ {d['kind']}: {d['detail']}"
                     + ('　（**死配置里的悬空引用** ⇒ 不影响运行时）'
                        if d.get('dead_config') else ''))
    rm = data.get('request_metrics') or {}
    if rm.get('state') == 'READ':
        r_rate = rm.get('rolling_24h_rate')
        lines.append(f"  端到端请求成功率（**真滚动 24h**，§5.46）: "
                     f"**{rm.get('rolling_24h_success')} / {rm.get('rolling_24h_total')}**"
                     + (f" = **{r_rate * 100:.1f}%**" if r_rate is not None else '')
                     + (f"　窗口起点 {rm.get('rolling_24h_cut')}"
                        if rm.get('rolling_24h_cut') else ''))
        for r in (rm.get('rolling_24h_reasons') or [])[:5]:
            lines.append(f"    · 拒因 `{r[0]}` × {r[1]}")
        rate = rm.get('window_rate')
        lines.append(f"  端到端请求成功率（**日历窗**：昨天零点起 ≈37h，非滚动 24h）: "
                     f"**{rm.get('window_success')} / {rm.get('window_total')}**"
                     + (f" = **{rate * 100:.1f}%**" if rate is not None else ''))
        for r in (rm.get('reasons') or [])[:5]:
            lines.append(f"    · 拒因 `{r.get('error_code')}` × {r.get('n')}")
        # ⚠⚠⚠ **§5.75：把「形状」和「能不能归因」也报出来** ——
        #   只报两个窗 = **只报一个被污染的数**（实测 295 次失败里 273 次来自
        #   一段连续 8 小时的事故）⇒ ⇒ 读者会拿被污染的数当「现状」。
        if rm.get('window_contaminated'):
            segs = [s for s in (rm.get('incident_segments') or []) if s.get('in_window')]
            for seg in segs[:3]:
                lines.append(f"  ⚠⚠⚠ **窗口被污染**：事故段 **{seg.get('from')} → {seg.get('to')}**"
                             f"（{seg.get('hours')} 小时、{seg.get('n')} 次请求、成功 {seg.get('ok')}）"
                             f" ⇒ ⇒ **这个成功率不能用来证明「恢复得怎么样」**")
        r6 = rm.get('recent_6h_rate')
        if r6 is not None:
            lines.append(f"  · **近 6 小时**（干净窗）: "
                         f"**{rm.get('recent_6h_success')} / {rm.get('recent_6h_total')}**"
                         f" = **{r6 * 100:.1f}%**")
        if rm.get('attributable') is False:
            lines.append("  ⚠⚠⚠ **失败不可归因**：请求账**没有**「要的是哪个模型」这一列 "
                         "⇒ ⇒ **分不清「业务失败」与「仪表自检」**"
                         " ⇒ ⇒ **上面那个数不是业务成功率**")
        # ⚠⚠⚠ **§5.76：失败归因** —— 把「业务失败」与「配置洞」分开，
        #   并给出**排除项可审计**的业务成功率。
        kinds = rm.get('failure_kinds') or {}
        if kinds:
            undetermined = kinds.get('UNCLASSIFIED', 0) + kinds.get('NO_AUDIT', 0)
            lines.append(
                "  · **失败归因**（滚动 24h，按**当次** `route_audits` 判定）: "
                f"业务失败 **{kinds.get('BUSINESS', 0)}** · "
                f"配置洞（要的模型**一个落点都没有**）**{kinds.get('CONFIG_HOLE', 0)}** · "
                f"不可判 **{undetermined}**")
            br = rm.get('business_rate')
            if br is not None:
                auditable = rm.get('business_rate_auditable')
                label = ('**业务成功率**' if auditable
                         else '**业务成功率上界**（排除项不可审计）')
                lines.append(
                    f"    · {label}: "
                    f"**{rm.get('rolling_24h_success')} / {rm.get('business_rate_total')}**"
                    f" = **{br * 100:.1f}%**"
                    f"（已排除配置洞；端到端口径是 "
                    f"{rm.get('rolling_24h_success')} / {rm.get('rolling_24h_total')}）")
            holes = rm.get('models_without_placement') or []
            if holes:
                lines.append(
                    "    · ⚠ **一个落点都没有的模型**: "
                    + "、".join(holes[:8]) + ("…" if len(holes) > 8 else "")
                    + " ⇒ ⇒ **这些请求不是「舰队失败」，是「模型压根不在路由表里」**")
            if rm.get('unattributed_failures'):
                lines.append(
                    f"    · ⚠ **{rm.get('unattributed_failures')} 次失败说不出是哪个模型**"
                    "（老数据 / 未接线）⇒ ⇒ **点不出名字**；"
                    "⚠ **这不影响上面的分类** ——「业务失败 / 配置洞」那条判据不需要名字"
                    "（§5.77 订正）")
        # ⚠⚠⚠ **§5.77：失败 → 后端归因**（爆炸半径 + 「声明 vs 执行」对账）——
        #   §5.77 实测：一次**后端级**判死会**同时打死那个后端的全部落点**，
        #   而账上**只看得到一条** ⇒ ⇒ 爆炸半径必须自己算出来。
        fb = data.get('failure_backends') or {}
        if fb.get('failure_by_backend'):
            lines.append(
                f"  · **失败归到后端**（§5.77）: "
                + "、".join(
                    f"**{b}**({fb['failure_by_backend'][b]['failed']} 次)"
                    for b in (fb.get('backends_killing_failures') or [])[:5]))
            for b in (fb.get('dead_backends_with_live_endpoint') or []):
                br = (fb.get('blast_radius') or {}).get(b) or {}
                lines.append(
                    f"    · ⚠⚠⚠ **{b}：所有落点都不可路由、端点却活着**"
                    f"（{br.get('backend_dead_placements')}/{br.get('backend_placements')} "
                    f"条落点全灭）⇒ ⇒ **不是模型不在，是整个后端被判死了**"
                    f"（版本契约那一类，§5.44）")
            br0 = (fb.get('blast_radius') or {}).get(
                (fb.get('backends_killing_failures') or [None])[0]) or {}
            if br0.get('backend_placements') is not None:
                dead = br0.get('backend_dead_placements')
                total = br0.get('backend_placements')
                lines.append(
                    f"    · **爆炸半径**（**当前**读数，不是当时那次事故的）: 最狠的那个后端有 "
                    f"**{dead}/{total}** 条落点不可路由")
                if dead:
                    lines.append(
                        f"      ⇒ ⇒ **账上只看得见其中一条**（被请求的那个模型）"
                        f" —— 其余的先被 `model_mismatch` 挡掉了（§5.77）")
        lines.append(f"  · 最后一次成功 {rm.get('last_success')}"
                     if rm.get('last_success') else '')
    else:
        lines.append(f"  端到端请求成功率: ⚠ **{rm.get('state')}**"
                     f"（{rm.get('detail') or rm.get('error') or '读不到'}）—— **不可判**")
    ma = data.get('model_availability') or {}
    if ma.get('state') == 'READ':
        rate = (ma.get('routable') / ma.get('total')) if ma.get('total') else None
        lines.append(f"  可路由模型数（§5.43）: **{ma.get('routable')} / "
                     f"{ma.get('total')}**"
                     + (f" = **{rate * 100:.1f}%**" if rate is not None else '')
                     + f"　判定 **{ma.get('verdict')}**")
        if ma.get('loaded_but_unavailable'):
            lines.append(f"    ⚠ **{ma['loaded_but_unavailable']} 个「加载着却不可路由」**"
                         f"（{'、'.join(ma.get('loaded_but_unavailable_ids') or [])[:80]}）"
                         f" —— **实物在、声明说不行**")
        for bid, rec in sorted((ma.get('per_backend') or {}).items(),
                                key=lambda kv: -kv[1]['placements']):
            lines.append(f"    · {bid}: 落点 {rec['placements']} · "
                         f"可路由 {rec['routable']}")
    else:
        lines.append(f"  可路由模型数（§5.43）: ⚠ **{ma.get('state')}**"
                     f"（{ma.get('detail') or ma.get('error') or '读不到'}）—— **不可判**")
    vc = data.get('version_compat') or {}
    if vc.get('state') == 'READ':
        lines.append(f"  后端版本兼容性（§5.44）: 判定 **{vc.get('verdict')}** —— "
                     f"{vc.get('detail')}")
    else:
        lines.append(f"  后端版本兼容性（§5.44）: ⚠ **{vc.get('state')}**"
                     f"（{vc.get('detail') or vc.get('error') or '读不到'}）—— **不可判**")
    dg = data.get('backend_diagnostics') or {}
    if dg.get('state') == 'READ':
        lines.append(f"  后端探活健康（§5.45）: 判定 **{dg.get('verdict')}** —— "
                     f"**{dg.get('killed_backends')} 个后端被判死**"
                     f"（模型级降级 {dg.get('degraded_models')}）")
        for n in (dg.get('killed_nodes') or [])[:4]:
            lines.append(f"    ⚠ {n.get('node_id')}: {n.get('killed')} 个后端 · "
                         f"{'/'.join(n.get('codes') or [])}")
    else:
        lines.append(f"  后端探活健康（§5.45）: ⚠ **{dg.get('state')}**"
                     f"（{dg.get('detail') or dg.get('error') or '读不到'}）—— **不可判**")
    # ⚠⚠⚠⚠⚠ **§5.80：部署漂移层** —— 「上游合了 PR，本机跑的是那一版吗」
    #   ⚠ **判据是「逐特征」** —— ⚠ **不是版本号**（两机都报 v3.4.0）
    dd = data.get('deploy_drift') or {}
    if dd.get('state') == 'READ':
        lines.append(f"  部署漂移（§5.80）: 判定 **{dd.get('verdict')}** —— "
                     f"在位 **{len(dd.get('present') or [])}** 条"
                     f" / 缺 **{len(dd.get('missing') or [])}** 条"
                     f" / 不可判 **{len(dd.get('unreadable') or [])}** 条")
        for nm in (dd.get('missing') or []):
            lines.append(f"    ✗ **缺 `{nm}`** ⇒ ⇒ **这一版没部署到这台机器**"
                         f"（⇒ **「上游合了」≠「本机生效了」）**")
        for nm in (dd.get('unreadable') or []):
            lines.append(f"    ⚠ **`{nm}` 不可判**（读不到 ≠ 缺）")
    elif dd:
        lines.append(f"  部署漂移（§5.80）: ⚠ **{dd.get('state')}**"
                     f" —— {dd.get('detail') or ''}")

    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：渲染也走【共享实现】** ——
    #   ⚠⚠⚥⚠⚥ **实测：这一段原先是各探针各写一份** ⇒ ⇒ ⚠ **已经分叉了**
    #   （⚠ **model 侧只显示 MISMATCH，goal 侧显示全部** ⇒ ⇒ **同一份事实两种长相**）
    #   ⇒ ⇒ ✅ **所以连渲染也抽成一份**（推广规则第二百一十版的同族）
    lines.extend(_dvm.render_declared_section(
        data.get('declared_vs_measured'), '方案声明 vs 本机读数（§5.85）'))

    # ⚠⚠⚠ **§5.78：权重存储依赖层** —— 「权重在哪个卷上 · 那个卷现在通不通」
    st = data.get('storage_dependency') or {}
    if st.get('state') == 'READ':
        lines.append(f"  权重存储依赖（§5.78）: 判定 **{st.get('verdict')}** —— "
                     f"模型根 **{st.get('model_root') or '—'}**")
        for vol in (st.get('external_volumes') or []):
            rec = (st.get('volumes') or {}).get(vol) or {}
            ident = rec.get('identity') or {}
            lines.append(
                f"    ⚠ 卷 **{vol}**: **{rec.get('readable')}**"
                f"（{rec.get('models')} 个模型的权重在上面）"
                f" · 身份 **{ident.get('Volume Name') or '—'}**"
                f" / `{ident.get('Device / Media Name') or '—'}`"
                f" / {ident.get('Protocol') or '—'}"
                f" / {ident.get('Device Location') or '—'}"
                f" · UUID `{ident.get('Volume UUID') or '—'}`")
        for vol, vfs in (st.get('volume_fsck') or {}).items():
            rec = vfs.get('fsck') or {}
            if vfs.get('fsck_state') == 'NO_RECORD':
                lines.append(
                    f"    ⚠⚠ **取证痕迹**: 卷 **{vol}** —— **没有任何 fsck 记录**"
                    f" ⇒ ⇒ ⚠ **「没留痕迹」≠「没出过事」**")
            elif vfs.get('fsck_state') == 'READ':
                lines.append(
                    f"    ⚠⚠⚠ **取证痕迹**: 卷 **{vol}** —— 最后一次 fsck "
                    f"**{rec.get('last') or '—'}** · result **{rec.get('last_result')}**"
                    f" · repairs **{rec.get('last_repairs')}**"
                    + (" ⇒ ⇒ **被判过不干净**" if rec.get('dirty') else ""))
            else:
                lines.append(
                    f"    ⚠ **取证痕迹**: 卷 **{vol}** —— "
                    f"**{vfs.get('fsck_state')}** ⇒ ⇒ **「坏过没有」不可判**")
        for sf in (st.get('single_point_failures') or [])[:6]:
            lines.append(
                f"    ⚠⚠⚠ **单点故障**: **{sf.get('model')}** 只有 **1** 条落点，"
                f"权重在 **{sf.get('volume')}** ⇒ ⇒ **那个卷一挂 ⇒ 这个模型 100% 不可用**")
        farm = st.get('repo_farm') or {}
        if farm.get('state') == 'READ':
            lines.append(
                f"    ⚠⚠⚠ **仓库软链农场**（{farm.get('path') or '—'}）: "
                f"**{len(st.get('repo_farm_broken') or [])} 条断链**"
                f"（共 {farm.get('links')} 条软链）"
                f" · 另有 **{len(st.get('repo_farm_unresolved') or [])} 条不可判**"
                f" ⇒ ⇒ **下一次 `app sync --apply` 会把断链物化进 App 的清单**")
        if not (st.get('external_volumes') or []):
            lines.append("    · 权重都在系统盘上 ⇒ **不随外置卷走**")
    else:
        lines.append(f"  权重存储依赖（§5.78）: ⚠ **{st.get('state')}**"
                     f"（{st.get('detail') or st.get('error') or '读不到'}）—— **不可判**")
    pa = data.get('port_attribution') or {}
    lines.append(f"  端口归属（§5.41 · {data['registry'].get('total_ports')} 条登记）: "
                 f"已归一 **{s.get('ports_attributed')}** · "
                 f"不可判 **{s.get('ports_unverifiable')}** · "
                 f"跨机转发 **{s.get('ports_forwarded')}** · "
                 f"**同一服务多机各一份 {s.get('service_multi_instance')} 个**"
                 f"（⚠ **在跑面** {pa.get('active_multi_instance_count', 0)} 个）")
    for svc, assets in sorted((pa.get('multi_instance_services') or {}).items()):
        active = (pa.get('active_multi_instance_services') or {}).get(svc) or []
        lines.append(f"    · 服务 `{svc}` **声明**在 **{len(assets)} 台**机器上各有实例：{assets}"
                     f" ⇒ 其中**实测在跑**的是：{active or '（无）'}")
    for r in pa.get('rows') or []:
        if r.get('verdict') == 'FORWARDED':
            lines.append(f"    · {r['asset_id']}:{r['port']} 监听在 {r['asset_id']}"
                         f" ⇒ **服务在 {r.get('service_machine')}**（转发端口）")
    for d in (pa.get('drift') or []):
        lines.append(f"    ⚠ {d['kind']}: {d['detail']}")
    if data['mode'] == 'fleet':
        lines.append(f"  端点实测: 读到 {amb['endpoints_read']} 个端点，"
                     f"不同模型名 {amb['distinct_model_names']} 个，"
                     f"**跨机器同名 {amb['shared_model_names']} 个**")
        for e in data['endpoints']:
            lines.append(f"    · {e.get('url')} → {e.get('state')}"
                         f"（模型数 {e.get('models')}）")
        if amb['shared_model_names']:
            lines.append('    ⚠ **同一个模型名在多台机器上都存在** —— '
                         '落点**不由路由表决定**（LM Link 池自行决定）')
    else:
        lines.append('  ⚠ 离线模式：**未测**端点（不发网络请求）'
                     ' —— 有意为之，CI 上没有推理端点')
    pv = data.get('placement_verification') or {}
    if pv:
        lines.append('  落点存在性核对（声明的落点真在它声明的端点上）: '
                     '判定 **%s** —— %s' % (pv.get('verdict'), pv.get('detail')))
        if pv.get('total'):
            lines.append('    声明落点 %d 条 · **当前可服务 %d** · 装了没加载 %d'
                         '（其中名字近似 %d）· **模型压根没有 %d** · 不可判 %d'
                         % (pv.get('total', 0), pv.get('exact', 0),
                            pv.get('not_loaded', 0), pv.get('not_loaded_maybe', 0),
                            pv.get('hard_missing', 0), pv.get('unverifiable', 0)))
            if pv.get('not_loaded_unreachable'):
                lines.append('    ⚠⚠ **装了没加载、但按需加载走不通 = %d 条**'
                             '（**装好了却永远用不上 ⇒ 矛盾，不是缺口**）'
                             % pv.get('not_loaded_unreachable', 0))
            if pv.get('served_rate') is not None:
                lines.append('    **当前可服务率 %.1f%%** · 含未加载 %.1f%%'
                             '（分母＝可判落点数）'
                             % (pv['served_rate'] * 100,
                                (pv.get('available_rate') or 0) * 100))
            for base, slot in sorted((pv.get('per_backend') or {}).items(),
                                     key=lambda kv: -kv[1].get('declared', 0)):
                lines.append('    · %-26s 声明 %2d / 可服务 %2d / 没加载 %2d / '
                             '**装好但用不上 %2d** / **没有 %2d**'
                             '（端点 %s，模型数 %s，库存 %s）'
                             % (base, slot.get('declared', 0), slot.get('exact', 0),
                                slot.get('not_loaded', 0),
                                slot.get('not_loaded_unreachable', 0),
                                slot.get('missing', 0),
                                slot.get('endpoint_state') or '—',
                                slot.get('endpoint_models')
                                if slot.get('endpoint_models') is not None else '—',
                                slot.get('endpoint_inventory')
                                if slot.get('endpoint_inventory') is not None else '—'))
            if pv.get('missing_examples'):
                lines.append('    ⚠ **模型压根没有**（库存里也没有，例）：')
                for m in pv['missing_examples'][:6]:
                    lines.append('      · %s → %s @ %s'
                                 % (m.get('placement_id'), m.get('backend_model_id'),
                                    m.get('base_url')))
            if pv.get('unreachable_examples'):
                lines.append('    ⚠⚠ **装好了却用不上**（库存里有，但该后端'
                             '**按需加载走不通** ⇒ 无控制通道，例）：')
                for m in pv['unreachable_examples'][:6]:
                    lines.append('      · %s → %s @ %s'
                                 % (m.get('placement_id'), m.get('backend_model_id'),
                                    m.get('base_url')))
            inv = pv.get('unrouted_inventory') or {}
            if inv.get('count'):
                lines.append('    ⚠ 反向缺口：端点上有货但路由表**没有落点** '
                             '—— %d 条（不同模型名 %d 个）；'
                             '这不等于坏（LM Link 池可能自行分流），'
                             '但**路由表视角下这些模型不可达**'
                             % (inv.get('count', 0), inv.get('distinct_names', 0)))
                for ex in (inv.get('examples') or [])[:4]:
                    lines.append('      · %s @ %s' % (ex.get('model_id'),
                                                     ex.get('url')))
        # ⚠⚠⚠ **模型归属层（§5.50 · §5.65）** —— 「这个模型实物在哪、文件在不在」
        #   ⇒ **四个桶处置方向完全不同，混报就是错的**
        #   ⇒ ⚠ **桶只说「索引层面」；「实物层面」由 `fs_candidates` 回答**
        mo = data.get('model_ownership') or {}
        if mo.get('state') == 'READ':
            b = mo.get('by_bucket') or {}
            lines.append('  模型归属层（§5.65）: 判定 **%s** —— %s'
                         % ('OK' if not (b.get('REMOTE_ONLY')
                                        or b.get('INDEX_STALE')
                                        or b.get('NOT_INDEXED')) else 'DRIFT',
                            mo.get('detail')))
            lines.append('    · **本机有实物、只是没加载 %d**（✅ 真能救）'
                         ' · **本机取不到 %d**（⚠ 路由挂本机就是错的）'
                         ' · **索引指到的地方没有 %d**（⚠ **不等于机器上没有**）'
                         ' · **索引里压根没有 %d**（⚠ **同样不等于机器上没有**）'
                         % (b.get('LOCAL_PRESENT', 0), b.get('REMOTE_ONLY', 0),
                            b.get('INDEX_STALE', 0), b.get('NOT_INDEXED', 0)))
            cm = mo.get('candidate_matched')
            if cm is None:
                lines.append('    · ⚠ **文件系统盘点不可判** ⇒ **候选匹配不可判**'
                             '（⚠ 不是「盘上一个候选都没有」）')
            elif cm:
                lines.append('    · ⚠⚠ **但文件系统盘点在盘上找到了 %d 条的候选目录**'
                             '（库里有 %s 个模型目录）⇒ **索引指不到 ≠ 机器上没有**'
                             % (cm, mo.get('fs_inventory_count')))
                shared = mo.get('candidate_shared_detail') or []
                if shared:
                    lines.append('    · ⚠⚠⚠ **另有 %d 个候选目录被多个落点同时指向**'
                                 ' ⇒ 路由表**声明了同一个实物两次**'
                                 % len(shared))
                    for row in shared[:3]:
                        lines.append('      · %s ← %s'
                                     % (row.get('path'),
                                        ' / '.join(row.get('models') or [])))
            for m in (mo.get('examples') or [])[:6]:
                lines.append('      · %s → %s（%s）%s'
                             % (m.get('backend_model_id'),
                                m.get('backend_id'),
                                m.get('bucket'),
                                ('  ' + (m.get('paths') or [''])[0][:60])
                                if m.get('paths') else ''))
                for cand in (m.get('fs_candidates') or [])[:2]:
                    lines.append('        候选目录：%s（%.1f GB）'
                                 % (cand.get('path'),
                                    (cand.get('bytes') or 0) / 1e9))
        else:
            lines.append('  模型归属层（§5.50）: ⚠ **%s** —— %s'
                         % (mo.get('state') or 'UNDECIDED',
                            mo.get('detail') or '不可判'))
    if data['config_drift']:
        lines.append(f"  声明与实测矛盾: {len(data['config_drift'])} 处")
        for d in data['config_drift']:
            lines.append(f"    ⚠ {d['kind']} @{d.get('host')}: {d['detail']}")
    else:
        lines.append('  声明与实测矛盾: **0 处**')
    verdict = {'SHARED': '**两台共用同一把 key（安全项）**',
               'DISTINCT': '✓ 各有一把 key',
               'UNDECIDED': '○ 未判定（读不到，不是「不共用」）'}.get(
                   s['key_verdict'], s['key_verdict'])
    lines.append(f"  判定: {verdict}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='模型/网关层只读探针')
    ap.add_argument('--root', default=DEFAULT_ROOT, help='仓库根目录')
    ap.add_argument('--mode', choices=('offline', 'fleet'), default=DEFAULT_MODE,
                    help='offline=只读本机（CI）；fleet=加测推理端点')
    ap.add_argument('--peer', default=None,
                    help='对机别名（如 mbp）—— 经它采集同一份只读脚本')
    ap.add_argument('--timeout', type=int, default=120)
    # ⚠⚠⚥⚠▣ **§5.114：远端盘点的截止时间（秒）**（⚠ **可注入** ⇒ ⇒ 每台机器各自调）
    ap.add_argument('--scan-timeout', type=int, default=45,
                    help='远端文件系统盘点的截止时间（秒）—— ⚠ 到了就报【不可判】'
                         '（⚠ 不是「空盘点」）')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-config-drift', action='store_true',
                    help='声明与实测自相矛盾时退出码 2（CI 用）')
    ap.add_argument('--fail-on-shared-key', action='store_true',
                    help='两台网关共用同一把 key 时退出码 3（安全项）')
    ap.add_argument('--fail-on-route-ambiguity', action='store_true',
                    help='有模型存在多个落点时退出码 4')
    ap.add_argument('--fail-on-declaration-drift', action='store_true',
                    help='本机专属声明漂移时退出码 5')
    args = ap.parse_args(argv)

    data = audit(args.root, args.mode, args.peer, args.timeout)
    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    data['provenance'] = provenance()
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))

    s = data['summary']
    # ⚠⚠⚥ **死配置里的悬空引用照实报**（⚠ `#40` 决议 · 2026-11-13 用户点头）
    #   ⇒ ⇒ **不判红 · 不改退出码**，⚠ 但**不许当没这回事**（⚠ 假红也得有名字）。
    for d in data.get('dead_config_drift') or []:
        print(f"死配置悬空引用（⚠ 不判红 · 不进门禁面）: "
              f"{d['kind']} @{d.get('host')}: {d['detail']}", file=sys.stderr)
    if args.fail_on_config_drift and data['config_drift']:
        for d in data['config_drift']:
            print(f"声明漂移: {d['kind']} @{d.get('host')}: {d['detail']}",
                  file=sys.stderr)
        return 2
    if args.fail_on_shared_key and s['key_shared']:
        print(f"两台网关共用同一把 key（指纹 {data['keys'].get('local_fingerprint')}）"
              f" —— 一台泄露即两台泄露", file=sys.stderr)
        return 3
    if args.fail_on_route_ambiguity and s['route_ambiguous']:
        print(f"路由歧义: {s['multi_placement_models']} 个模型有多个落点"
              f" —— 同一个模型名会落到不同物理机", file=sys.stderr)
        return 4
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            data.get('declared_vs_measured')):
        print('本机声明漂移: %s' % data['declared_vs_measured'].get('detail'),
              file=sys.stderr)
        return 5
    return 0


if __name__ == '__main__':
    sys.exit(main())
