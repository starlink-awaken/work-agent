#!/usr/bin/env python3
"""bot 派工端只读探针：回答「派工端到底能不能把工单送出去」。

**这是 §4.5 集群（bot 池）角度的第一个只读探针** —— 该角度此前**一个读数都没有**
（§5.13 自审实测出的 4 个缺口之一）。

方案 §4.5 的结论是「**协议已部署，缺的只是派工端**」。这个结论此前**不可复跑**：
它靠一次性人工盘点得出，而最关键的那条（bot 侧 `/opt/lb-worker/` 下有没有工单历史）
**需要 SSH 进 bot** —— 而 bot 的登录通道**现在是断的**（实测 `Permission denied
(publickey,password)`）⇒ 那条结论**今天已经读不到了**。

本探针换一条**不需要 SSH 进 bot** 的路：**bot 的 worker 提供只读的 `GET /metrics`**，
直接返回 `total / succeeded / failed / rejected / by_cmd` ——
**「派工端有没有送出过工单」因此变成一条可复跑的读数**。

## 三处必须分开的读数（这一轮反复出现的病）

| 读数 | 「读不到」长什么样 | 「真的是 0」长什么样 |
|---|---|---|
| bot 可达性 | 没测（离线模式／`timeout`＝主机不可达） | — |
| worker 状态 | — | `refused`（**主机在、端口无服务**）≠ 不可达 |
| 派工工单数 | `/metrics` 读不到（`total=None`） | `total == 0`（**读到了 metrics，值就是 0**） |
| 派工目标集合 | `daily_jobs.sh` 读不到 | 目标集合里**确实一个 bot 都没有** |
| 逐机身份 | 只有 `worker_id`（hostname 层） | machine-id **读不到**（通道断／没给对 identity）≠ **没有** |

## 两个模式（这是 CI 能跑的前提）

* `--mode offline`（默认）—— **只读本机声明**，**不发任何网络请求**。
  CI 跑这个：GitHub runner 到 `192.168.77.0/24` 必然全 timeout，
  拿它判「bot 掉了」是**假红**。
* `--mode fleet` —— 加测 bot 舰队。**必须在派工端宿主（MBP）上跑**：
  mini 到 `192.168.77.0/24` 实测全 timeout，那是**结构性约束**，不是故障。

## 身份核对的两个层级

`/health` 自报的 `worker_id` 只能核到 **hostname 层**；
machine-id 是**逐机身份**的地面真值，**只能 SSH 进去读**（`--probe-ssh`，
默认关）。**读不到 machine-id ≠ 没有 machine-id** —— 两层分开报，
不合并成一个「身份未确认」。
⚠ **必须用对 identity**（§5.39 实测订正）：单位实验网用 `~/.ssh/id_ed25519_um870`
（**仅存 MBP**）。不指定它 ⇒ ssh 拿**默认 key** ⇒ `Permission denied`
⇒ **看起来像「通道断了」，其实是测法问题**（实测：换对 key 后 **5 台 machine-id 全部 READ**）。

**只读**：只发 `GET`、只做 TCP connect、只读文件与源码；
**不 SSH 进 bot 做任何写操作**、**不写任何文件**、**不派任何工单**。

用法：
    python3 scripts/bot_dispatch_probe.py                        # 离线声明对账（CI 用）
    python3 scripts/bot_dispatch_probe.py --mode fleet            # 在派工端宿主上实测舰队
    python3 scripts/bot_dispatch_probe.py --mode fleet --ssh mbp  # 从别处经派工端宿主测
    python3 scripts/bot_dispatch_probe.py --mode fleet --probe-ssh  # 追加读 machine-id
    python3 scripts/bot_dispatch_probe.py --json
    python3 scripts/bot_dispatch_probe.py --fail-on-registry-drift      # 退出码 2
    python3 scripts/bot_dispatch_probe.py --mode fleet --fail-on-worker-down          # 退出码 7
    python3 scripts/bot_dispatch_probe.py --mode fleet --fail-on-identity-mismatch   # 退出码 8
    python3 scripts/bot_dispatch_probe.py --fail-on-unwired-dispatch    # 退出码 9

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-registry-drift` 且声明之间自相矛盾；
7 = `--fail-on-worker-down` 且有 bot 的 worker 未监听；
8 = `--fail-on-identity-mismatch` 且 worker 身份/协议与注册表对不上；
9 = `--fail-on-unwired-dispatch` 且 bot 池从未接入派工目标。
10 = `--fail-on-declaration-drift` 且本机专属的方案声明与读数不一致。
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys

# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：声明 vs 读数的比较逻辑【不在本文件里】** ——
#   ⚠ **它在 `scripts/_declared_vs_measured.py`（共享实现，唯一一份字节）**
#   ⇒ ⇒ ✅ **既被各探针调用、又被合同测试直接执行** ⇒ ⇒ **不可能再分叉**
#   ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
#   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.85 的唯一真源

# ⚠⚠⚥⚠▣⚠⚥ **§5.85：本探针的声明白名单** ——
#   ⚠ **只有下面这张表里的路径可被核对**（⚠ **不许让文档指定任意 JSON 路径**）
DECLARED_METRICS = {
    # ⚠⚠⚥ **§7「bot 池工单数 / 回执率」那行** ——
    'bot_pool.jobs_bots_observed': ('summary', 'jobs_bots_observed'),
    'bot_pool.bots_declared': ('summary', 'bots_declared'),
    'bot_pool.dispatch_targets': ('summary', 'bot_dispatch_targets'),
    # ⚠⚠⚥ **§7「派工链：协议客户端 / 身份覆盖」那行** ——
    #   ⚠ **「协议客户端 = 0」是清单型判据** ⇒ ⇒ ✅ **折成计数**（§5.83）
    'dispatch.protocol_client_hits': ('protocol_client', 'hit_count'),
    'dispatch.fleet_token_gap': ('summary', 'fleet_token_gap'),
    # ⚠⚠⚥⚠▣⚠▣ **§5.86：「闲置算力」那行** ——
    #   ⚠ **口径 = 池里声明了、但没有任何派工目标点名的 bot 数**（纯本地、可复现）
    'bot_pool.idle_declared_bots': ('summary', 'idle_declared_bots'),
}


def declared_section(data, plan_path=None):
    """**第 14 面**（「方案声明 vs 本机读数」）—— **只读** —— **薄封装**。

    ⚠⚠⚥⚠⚥⚠⚥ **§5.85：比较逻辑在共享实现里**
    （`scripts/_declared_vs_measured.py`）—— ⚠ **本探针只提供两样东西**：
    ① **自己的白名单**（`DECLARED_METRICS`）② **自己的读数段**
    ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）。

    ⚠⚠⚥⚠⚥⚠⚥ **为什么单独抽成一个函数** —— ⚠ **判据要打在
    「调用方 → 被调方」的那条接线上**（推广规则第二百零三版）
    ⇒ ⇒ ✅ **这样合同测试能直接调用它**（⚠ **不许只测文本**）。
    """
    return _dvm.declared_vs_measured(
        {'summary': data.get('summary') or {},
         'protocol_client': data.get('protocol_client') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)


DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OPS_CONFIG = 'scripts/ops_engine/config/ops_config.json'
ASSET_CONFIG = 'config/assets.json'
ANCHOR_CONFIG = 'config/machine-anchors.json'
DAILY_JOBS = 'scripts/daily_jobs.sh'
INVENTORY_CSV = 'local-brain-agent-handoff-v4/docs/04-ASSET-INVENTORY.csv'
MINI_INVENTORY_MD = 'tasks/MINI-INVENTORY.md'
EXPECTED_PROTOCOL = 'lb-task/0.1'
DEFAULT_BOT_PORT = 8080
DEFAULT_WORKSPACE = os.path.expanduser('~/Workspace')
# ⚠ 单位实验网的 SSH identity（**仅存 MBP**）—— 不指定它 ⇒ ssh 用默认 key
#   ⇒ `Permission denied` ⇒ **看起来像「通道断了」**，其实是测法问题（§5.39 实测订正）
DEFAULT_IDENTITY = '~/.ssh/id_ed25519_um870'

# 派工目标声明：`W101="http://192.168.77.11:8080"`
TARGET_RE = re.compile(r'^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*"https?://([^/"]+)"',
                       re.M)
# machine-id 锚点：`machine-id 8fab20ecaa1f423e85e68cf1319c5f08`
# （MD 里常写成 `machine-id \`8fab…\`` —— 反引号要能吃掉）
MACHINE_ID_RE = re.compile(r'machine-id\s+[`\'"]?([0-9a-f]{8,32})', re.I)
# bot 命名：`bot-01` / `Mac mini Intel #1`
BOT_NAME_RE = re.compile(r'^bot-(\d{1,2})$')

# 注入到**测量宿主**上跑的只读测量脚本 ——
# 固定模板、可审计、只发 GET + 只做 TCP connect，**不写任何东西**。
# 参数（ips / port）**填进脚本体**再走 stdin —— 不能走命令行：
# 远端是 zsh，会把 `[192.168.77.21, ...]` 当 glob 展开（实测 `bad pattern`）。
MEASURE_SCRIPT = r'''
import json, socket, urllib.request, urllib.error
IPS = __IPS__
PORT = __PORT__
out = []
for ip in IPS:
    rec = {"ip": ip, "tcp": None, "health": None, "metrics": None}
    s = socket.socket()
    s.settimeout(3)
    try:
        s.connect((ip, PORT))
        rec["tcp"] = "OPEN"
    except ConnectionRefusedError:
        rec["tcp"] = "REFUSED"
    except socket.timeout:
        rec["tcp"] = "TIMEOUT"
    except OSError as e:
        rec["tcp"] = "OSERROR:%s" % type(e).__name__
    finally:
        s.close()
    for path, key in (("/health", "health"), ("/metrics", "metrics")):
        try:
            with urllib.request.urlopen("http://%s:%d%s" % (ip, PORT, path),
                                        timeout=4) as r:
                rec[key] = json.loads(r.read(2000).decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            rec[key] = {"_http_error": e.code}
        except Exception as e:
            rec[key] = {"_error": type(e).__name__}
    out.append(rec)
print(json.dumps(out))
'''


def _now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')


def _read(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


# ── 声明侧 ───────────────────────────────────────────────────────────

def load_bot_pool(root, config_rel=OPS_CONFIG):
    """从**权威清单**读 bot 池（`ops_config.json` 的 `bots_fleet`）。"""
    text = _read(os.path.join(root, config_rel))
    if text is None:
        return {'error': '读不到 %s' % config_rel, 'bots': [], 'source': config_rel}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'error': '解析 %s 失败: %s' % (config_rel, exc), 'bots': [],
                'source': config_rel}
    bots = data.get('bots_fleet') or []
    out = []
    for b in bots:
        out.append({
            'ip': b.get('ip'),
            'hostname': b.get('hostname'),
            'role': b.get('role'),
            'type': b.get('type'),
            'os_version': b.get('os_version'),
            'cpu_cores': b.get('cpu_cores'),
            'memory_gb': b.get('memory_gb'),
        })
    return {'error': None, 'bots': out, 'source': config_rel}


def bots_declared_count(pool):
    """⚠ **派工表登记的 bot 台数**（§5.152）—— ⚠ **这条算式只有这一份**。

    ⚠⚠⚥⚠▣ **⚠ 为什么把它抽出来**（§5.152 的实测）——
    ⚠ **CI 上算「声明漂不漂」的那一层必须是【机器无关】的**：
    ⚠ **声明是逐机器的**（⚠ 〔机检 `x.y=N` @Mac-mini〕⇒ ⇒ **CI 上没有「本机」**
    ⚠ ⇒ ⇒ ⇒ **探针自己的声明面在 CI 上恒「不可判」** ⇒ ⇒ **把它接进 CI 只会是假绿**）
    ⚠ ⇒ ⇒ **所以要有一层直接引探针的算式** ⇒ ⇒ ⇒ **不许在别处再数一遍**（§5.85）。
    """
    return len(pool.get('bots') or [])


def load_bots_declared(root, config_rel=OPS_CONFIG):
    """⚠ **纯仓内**：派工表登记的 bot 台数（§5.152）⇒ ⇒ **(值, 错误)**。

    ⚠⚠⚥ **⚠ 读不到 ⇒ 返回错误、不是 0**（⚠ 「读不到 ≠ 0 ≠ 不在」⇒ §5.60）
    ⚠ **⇒ 而探针自己的 summary 保持原样**（⚠ `bots_declared_count` ⇒ 读不到时是 0
    ⚠ ⇒ ⇒ 那是**既有行为**，⚠ **本波不改任何判据口径** ⇒ ⇒ 已登记为待点头项）。
    """
    pool = load_bot_pool(root, config_rel)
    if pool.get('error'):
        return None, pool['error']
    return bots_declared_count(pool), None


def load_asset_links(root, config_rel=ASSET_CONFIG):
    """读**第二份注册表**里指向该 bot 池的资产条目。

    这是本轮发现的**同一病的另一个面**：`config/assets.json` 里
    `intel-mini-01..05` 的 `authority_path` **就是** `ops_config.json`，
    但**逐机没有任何字段把两者连起来**（`observed_specs` 全空、无 IP），
    连「是否同一批设备」都写进了 `role` 里说「尚未确认」。

    ⇒ 池级有链接，**逐机没有链接** —— 分开报，不合并成一句「身份未确认」。
    """
    text = _read(os.path.join(root, config_rel))
    if text is None:
        return {'error': '读不到 %s' % config_rel, 'assets': [],
                'source': config_rel, 'link': 'UNKNOWN'}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'error': '解析 %s 失败: %s' % (config_rel, exc), 'assets': [],
                'source': config_rel, 'link': 'UNKNOWN'}
    pool_rel = OPS_CONFIG
    linked = []
    all_assets = [a for a in (data.get('assets') or []) if isinstance(a, dict)]
    for a in data.get('assets') or []:
        if (a.get('authority_path') or '') == pool_rel:
            specs = a.get('observed_specs') or {}
            linked.append({
                'asset_id': a.get('asset_id'),
                'domain': a.get('domain'),
                'reachability': a.get('reachability'),
                'collection_policy': a.get('collection_policy'),
                'observed_specs_empty': not specs,
                # 逐机连线靠**物理身份**（machine-id），**不是 IP** ——
                # `config/assets.json` 禁止出现 IPv4（`fleet_observe.registry_errors`）
                # ⇒ IP 口径那条路**结构上不可达**（§5.40：死分支已删）。
                'machine_id': specs.get('machine_id'),
                'role_text': (a.get('role') or '')[:120],
            })
    # 逐机连线强度：有 machine-id ＝ 逐机可对账；只有池级 authority_path ＝ 仅池级
    link = 'NONE'
    if linked:
        link = 'POOL_LEVEL_ONLY'
        if any(a['machine_id'] for a in linked):
            link = 'PER_MACHINE'
    return {'error': None, 'assets': linked, 'source': config_rel,
            'link': link, 'total_assets': len(all_assets),
            # ⚠ **全表**索引（不是「指向本池」那个子集）——
            #   锚点表里的家庭域/宿主/VM 条目不在子集里（§5.40 实测踩到过）
            'by_id': {a.get('asset_id'): a for a in all_assets}}


# ── 机器锚点（§5.40）───────────────────────────────────────────────

def load_anchors(root, rel=ANCHOR_CONFIG):
    """读**机器锚点表** —— 跨线的「同一台机器」判定基准。

    ⚠ 这张表**不授予任何动作**，也不裁决在线状态；
    它只回答一个问题：**这几处写法是不是同一台机器**。

    ⚠ 读不到 ≠ 没有锚点 ⇒ `state=UNREADABLE`，锚点数为 `None`（**不是 0**）。
    """
    text = _read(os.path.join(root, rel))
    if text is None:
        return {'state': 'UNREADABLE', 'source': rel, 'anchors': [],
                'not_anchored': [], 'count': None, 'error': '读不到 %s' % rel}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'state': 'READ_ERROR', 'source': rel, 'anchors': [],
                'not_anchored': [], 'count': None,
                'error': '解析 %s 失败: %s' % (rel, exc)}
    if data.get('schema_version') != 'work-agent.machine-anchors/v1':
        return {'state': 'SCHEMA_UNKNOWN', 'source': rel, 'anchors': [],
                'not_anchored': [], 'count': None,
                'error': '不认识的 schema_version: %r' % data.get('schema_version')}
    anchors = [a for a in (data.get('anchors') or []) if isinstance(a, dict)]
    return {'state': 'READ', 'source': rel, 'anchors': anchors,
         'not_anchored': data.get('not_anchored') or [],
            'count': len(anchors), 'error': None,
         'measured_at': data.get('measured_at')}


def load_fleet_nodes(root, rel=OPS_CONFIG):
    """读**权威清单认识的全部机器**（`nodes` ＋ `bots_fleet`）。

    ⚠ **两视图分开**（§5.39）：执行池是 `type == 'bot'` 的那几台；
    这里要的是「**哪几处声明认识这台机器**」⇒ 含 `type: infra` 的 PBS 宿主。
    """
    text = _read(os.path.join(root, rel))
    if text is None:
        return {'state': 'UNREADABLE', 'source': rel, 'nodes': [],
                'count': None, 'error': '读不到 %s' % rel}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'state': 'READ_ERROR', 'source': rel, 'nodes': [],
                'count': None, 'error': '解析 %s 失败: %s' % (rel, exc)}
    nodes = list(data.get('nodes') or []) + list(data.get('bots_fleet') or [])
    return {'state': 'READ', 'source': rel, 'nodes': nodes,
            'count': len(nodes), 'error': None}


def audit_anchors(anchors, fleet, assets):
    """锚点表 ↔ 两份注册表 的三方对账（§5.40）。

    **判据边界（沿用两桶）**：
      * **矛盾 → drift（判红）**：两处说同一台机器，却给出**不同的物理身份或端点**。
      * **缺口 → gaps（只报告）**：某台机器还没有锚点 / 锚点没有物理身份。

    ⚠ **不猜**：锚点表没写的机器就是「没锚」，不是「不匹配」。
    """
    drift = []
    gaps = []
    rows = []
    asset_by_id = assets.get('by_id') or {}
    if not asset_by_id:
        asset_by_id = {a.get('asset_id'): a
                       for a in (assets.get('assets') or [])}
    fleet_by_name = {}
    for node in fleet or []:
        name = node.get('hostname')
        if name:
            fleet_by_name.setdefault(name, node)
    seen_anchor = {}
    seen_identity = {}
    for a in anchors or []:
        aid = a.get('anchor_id')
        ident = (a.get('identity') or {}).get('value')
        row = {'anchor_id': aid, 'asset_id': a.get('asset_id'),
               'fleet_name': a.get('fleet_name'), 'identity': ident,
               'verdict': 'CONSISTENT', 'problems': []}

        def bad(kind, detail):
            row['verdict'] = 'CONFLICT'
            row['problems'].append(kind)
            drift.append({'kind': kind, 'detail': detail})

        if not aid:
            bad('anchor_missing_id', '锚点条目没有 anchor_id: %s' % str(a)[:60])
        elif aid in seen_anchor:
            bad('duplicate_anchor_id', 'anchor_id 重复: %s' % aid)
        else:
            seen_anchor[aid] = True
        if ident:
            if ident in seen_identity and seen_identity[ident] != aid:
                bad('duplicate_machine_identity',
                    '%s 与 %s 用了同一个物理身份 %s'
                    % (seen_identity[ident], aid, ident))
            else:
                seen_identity.setdefault(ident, aid)
        else:
            gaps.append({'kind': 'anchor_without_identity',
                         'detail': str(aid)})

        # ① 资产注册表（家庭域 + 云端登记）
        asset_id = a.get('asset_id')
        if asset_id:
            asset = asset_by_id.get(asset_id)
            if asset is None:
                bad('anchor_asset_missing',
                    '%s 指向 assets.json 里不存在的 %s' % (aid, asset_id))
            else:
                if asset.get('domain') != a.get('domain'):
                    bad('anchor_domain_conflict',
                        '%s 说域是 %s，assets.json 说 %s'
                        % (aid, a.get('domain'), asset.get('domain')))
                asset_mid = (asset.get('observed_specs') or {}).get('machine_id')
                if asset_mid and ident and asset_mid != ident:
                    bad('anchor_machine_id_conflict',
                        '%s 说 %s，assets.json 的 %s 说 %s'
                        % (aid, ident, asset_id, asset_mid))
        # ② 单位实验网权威清单
        fname = a.get('fleet_name')
        if fname:
            node = fleet_by_name.get(fname)
            if node is None:
                bad('anchor_fleet_missing',
                    '%s 指向权威清单里不存在的 %s' % (aid, fname))
            else:
                primary = (a.get('endpoints') or {}).get('primary')
                if primary and node.get('ip') and primary != node.get('ip'):
                    bad('anchor_endpoint_conflict',
                        '%s 说 %s 是 %s，权威清单说 %s'
                        % (aid, fname, primary, node.get('ip')))
                node_mid = node.get('machine_id')
                if node_mid and ident and node_mid != ident:
                    bad('fleet_machine_id_conflict',
                        '%s 说 %s，权威清单的 %s 说 %s'
                        % (aid, ident, fname, node_mid))
                aref = node.get('asset_ref')
                if aref and asset_id and aref != asset_id:
                    bad('fleet_asset_ref_conflict',
                        '%s 说 %s，权威清单的 %s 反向指 %s'
                        % (aid, asset_id, fname, aref))
        rows.append(row)

    # ③ 覆盖完整性：权威清单里**每台**机器都该有锚点（没有 ⇒ 缺口，不是矛盾）
    anchored = {r.get('fleet_name') for r in rows if r.get('fleet_name')}
    for node in fleet or []:
        name = node.get('hostname')
        if name and name not in anchored:
            gaps.append({'kind': 'fleet_unanchored', 'detail': str(name)})
    return drift, gaps, rows


def read_dispatch_targets(root, jobs_rel=DAILY_JOBS):
    """从 `daily_jobs.sh` 读**派工目标集合**。

    这是「派工端到底往哪儿派」的权威出处 —— 目标里没有 bot，
    就说明**派工端从来没打算往 bot 派**（而不是「派了但失败」）。
    """
    text = _read(os.path.join(root, jobs_rel))
    if text is None:
        return {'error': '读不到 %s' % jobs_rel, 'targets': [],
                'bot_targets': [], 'target_count': None}
    targets = []
    for m in TARGET_RE.finditer(text):
        host = m.group(2)
        ip = host.split(':')[0]
        port = None
        if ':' in host:
            try:
                port = int(host.rsplit(':', 1)[1])
            except ValueError:
                port = None
        targets.append({'name': m.group(1), 'host': host, 'ip': ip,
                        'port': port})
    return {'error': None, 'targets': targets, 'target_count': len(targets),
            'source': jobs_rel}


def find_dispatcher_code(workspace):
    """**从源码推导** mesh 派工器的真实路径 —— 不写死。

    方案 §4.5 写的是 `packages/mesh/.../worker/dispatcher.py`（近似路径），
    实际在 `projects/aetherforge/packages/mesh/src/compute_mesh/worker/dispatcher.py`。
    """
    hits = []
    for base in ('projects', 'packages'):
        root = os.path.join(workspace, base)
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames
                           if d not in ('node_modules', '.venv', 'venv',
                                        '__pycache__', 'site-packages', '.git')]
            for fn in filenames:
                if fn == 'dispatcher.py':
                    full = os.path.join(dirpath, fn)
                    if 'mesh' in full:
                        hits.append(os.path.relpath(full, workspace))
    return sorted(hits)


def find_protocol_client(workspace, protocol='lb-task'):
    """**从源码推导**：有没有代码**讲这个协议**（当派工端用）。

    ⚠ **推广规则第二十六版（2026-10-23）**：`find_dispatcher_code` 找到的是
    **compute_mesh** 的 dispatcher —— 而 bot 池只讲 **lb-task/0.1**。
    ⇒ **「找到了派工器代码」不等于「派工端可用」**：两者**根本不是同一个协议**。

    ⚠ 只扫**代码**（`.py/.sh/.js/.ts`）—— **协议文档存在 ≠ 客户端实现存在**。

    ⚠ **推广规则第二十七版（2026-10-23）**：「一个都没扫到」有两种完全不同的
    含义 —— ① 扫过了，代码里确实没有（**真的 0**）② **根本没扫到东西**
    （workspace 不存在／没有代码目录，CI 上就是这样）⇒ 后者必须报 `UNKNOWN`
    （**不可判**），**不能**报 `NO_CLIENT` —— 那会是一个**假 0**。
    """
    hits = []
    scanned = 0
    roots_read = []
    skip = ('node_modules', '.venv', 'venv', '__pycache__', 'site-packages',
            '.git', 'dist', 'build')
    for base in ('projects', 'packages', 'bin', 'scripts'):
        root = os.path.join(workspace, base)
        if not os.path.isdir(root):
            continue
        roots_read.append(base)
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in skip]
            for fn in filenames:
                if not fn.endswith(('.py', '.sh', '.js', '.ts')):
                    continue
                full = os.path.join(dirpath, fn)
                scanned += 1
                try:
                    with open(full, 'r', encoding='utf-8', errors='replace') as fh:
                        body = fh.read()
                except (OSError, IOError):
                    continue
                if protocol in body:
                    hits.append(os.path.relpath(full, workspace))
    if not roots_read:
        verdict = 'UNKNOWN'
        detail = ('workspace 下**一个代码目录都没有**（%s）⇒ **不可判**'
                  '（没扫到 ≠ 没有客户端）' % workspace)
    elif scanned == 0:
        verdict = 'UNKNOWN'
        detail = ('扫了 %s 个目录但**零个代码文件** ⇒ **不可判**'
                  '（没扫到 ≠ 没有客户端）' % len(roots_read))
    elif hits:
        verdict = 'CLIENT_EXISTS'
        detail = '有 %s 个文件讲这个协议' % len(hits)
    else:
        verdict = 'NO_CLIENT'
        detail = ('扫了 %s 个代码文件，**零个**讲 `%s`'
                  % (scanned, protocol))
    # ⚠⚠⚥⚠▣⚠▣ **§5.85：清单型判据【折成计数】**（§5.83 的纪律）——
    #   ⚠ **「协议客户端 = 0」要能当声明** ⇒ ⇒ **声明比的是【数】**
    #   ⇒ ⇒ ✅ **所以这里给 `hit_count`**（⚠ **清单仍保留**，不丢信息）
    return {'hits': sorted(hits), 'hit_count': len(hits),
            'scanned_files': scanned,
            'protocol': protocol,
            'roots_read': roots_read,
            'detail': detail,
            'verdict': verdict}


def audit_token_coverage(root, fleet_size=None, secrets_rel='.secrets'):
    """**身份**段：派工端要用的 token，`.secrets/` 里有没有。

    ⚠ **只数文件名与存在性**，**绝不读 token 内容、绝不打印**。
    ⚠ 只算 **worker** token —— `pve-token` 之类是别的凭据，混进来会把缺口算错。

    ⚠ **推广规则第二十七版（2026-10-23）**：「读不到」必须与「真的是 0」分开：
    - 派工端脚本**读不到** ⇒ 不知道它要哪些 token ⇒ `UNKNOWN`（**不可判**），
      **不能**报 `PAIRED`（那会把「没读到」算成「配齐了」）；
    - 脚本**读到了但一个 token 都不提** ⇒ `NO_TOKEN_REQUIRED`
      （这是脚本改了形态，**不是**「token 都齐」）。
    """
    out = {'secrets_dir': secrets_rel, 'secrets_readable': False,
           'dispatch_script_readable': False,
           'token_files': [], 'required': [], 'missing': [],
           'fleet_size': fleet_size, 'fleet_token_gap': None,
           'verdict': 'UNKNOWN', 'detail': ''}
    secrets = os.path.join(root, secrets_rel)
    if os.path.isdir(secrets):
        out['secrets_readable'] = True
        try:
            names = sorted(os.listdir(secrets))
        except OSError:
            names = []
        out['token_files'] = [n for n in names
                              if n.lower().startswith('worker-token')]
    required = []
    text = _read(os.path.join(root, 'scripts', 'daily_jobs.sh'))
    if text is not None:
        out['dispatch_script_readable'] = True
        for match in re.finditer(r'worker-token-([A-Za-z0-9_.-]+)', text):
            filename = 'worker-token-%s' % match.group(1)
            if filename not in required:
                required.append(filename)
    out['required'] = required
    out['missing'] = [name for name in required
                      if name not in out['token_files']]
    if not out['dispatch_script_readable']:
        out['verdict'] = 'UNKNOWN'
        out['detail'] = ('派工端脚本读不到 ⇒ **不可判**'
                         '（读不到 ≠ 没有 token）')
    elif not out['secrets_readable']:
        out['verdict'] = 'UNKNOWN'
        out['detail'] = '`.secrets/` 读不到 ⇒ **不可判**（读不到 ≠ 没有 token）'
    elif not required:
        out['verdict'] = 'NO_TOKEN_REQUIRED'
        out['detail'] = '派工端脚本里**一个 token 都不提** ⇒ 形态已变，**不可判**'
    elif out['missing']:
        out['verdict'] = 'MISSING'
        out['detail'] = '派工端要 %s 个 worker token，缺 %s' % (
            len(required), ' · '.join(out['missing']))
    else:
        out['verdict'] = 'PAIRED'
        out['detail'] = '派工端要的 %s 个 worker token 都在' % len(required)
    if fleet_size is not None and out['secrets_readable']:
        out['fleet_token_gap'] = max(0, fleet_size - len(out['token_files']))
    return out


def classify_declared_state(evidence):
    """把一句「装机状态声明」归成三档。

    ⚠ **「未盘点」≠「没装」** —— 这是本探针最容易被误读的一处：
    声明只说「没盘点过」，它**既不能证明装了，也不能证明没装**。
    """
    e = (evidence or '').strip()
    if not e:
        return 'UNKNOWN'
    if '实机已验证' in e or '已验证' in e:
        return 'INSTALLED_VERIFIED'
    if '未盘点' in e or '待盘点' in e or '待装' in e or '已购' in e:
        return 'NOT_INVENTORIED'
    return 'UNKNOWN'


def read_declared_inventory(root, csv_rel=INVENTORY_CSV, md_rel=MINI_INVENTORY_MD):
    """读**两处**逐机声明（L3 冻结基线 CSV ＋ 现行运维 MD）。

    两处都是「声明」，**都不是实测** —— 它们的作用是给实测一个**对账基准**。

    **归属规则**（学 §5.13 的教训：声明散在散文里不可靠）：
    * **装机状态**只认 CSV 的 `evidence` 列 —— 那一列**就是**「装没装」的声明。
    * MD 是**活文档**（含多处时间线的订正），只取 **machine-id** 与**角色**，
      **不允许它改写装机状态** —— 否则会把「文档里的历史订正」当成「现状声明」。
    * 两处都给了 machine-id 时**互相比对** —— 不一致是**真矛盾**。
    """
    out = {'source': [csv_rel, md_rel], 'by_host': {}, 'errors': []}

    def _slot(name):
        return out['by_host'].setdefault(name, {
            'hostname': name,
            'declared_state': 'UNKNOWN',
            'declared_state_text': '',
            'declared_roles': [],
            'machine_ids': [],
        })

    # —— CSV：planned_name / evidence（装机状态）/ role / notes（machine-id） ——
    csv_path = os.path.join(root, csv_rel)
    if os.path.exists(csv_path):
        try:
            with open(csv_path, encoding='utf-8-sig', newline='') as fh:
                rows = list(csv.reader(fh))
            for row in rows[1:]:
                if len(row) < 10:
                    continue
                name = (row[1] or '').strip()
                if not BOT_NAME_RE.match(name):
                    continue
                rec = _slot(name)
                rec['declared_state'] = classify_declared_state(row[8])
                rec['declared_state_text'] = (row[8] or '')[:80]
                role = (row[7] or '').strip()
                if role and role not in rec['declared_roles']:
                    rec['declared_roles'].append(role[:40])
                mid = MACHINE_ID_RE.search(row[9] or '')
                if mid:
                    rec['machine_ids'].append({'source': csv_rel,
                                               'value': mid.group(1)})
        except (OSError, ValueError) as exc:
            out['errors'].append('%s 解析失败: %s' % (csv_rel, exc))
    else:
        out['errors'].append('读不到 %s' % csv_rel)

    # —— MD 表：`| bot-01 | 硬件 | ... |` —— 只取 machine-id 与角色 ——
    md_path = os.path.join(root, md_rel)
    md_text = _read(md_path)
    if md_text is None:
        out['errors'].append('读不到 %s' % md_rel)
    else:
        for line in md_text.splitlines():
            stripped = line.strip()
            if not stripped.startswith('|'):
                continue
            cells = [c.strip() for c in stripped.strip('|').split('|')]
            if not cells:
                continue
            name = cells[0].strip('* ')
            if not BOT_NAME_RE.match(name):
                continue
            rec = _slot(name)
            blob = ' '.join(cells)
            mid = MACHINE_ID_RE.search(blob)
            if mid:
                rec['machine_ids'].append({'source': md_rel,
                                           'value': mid.group(1)})
            # 角色列固定在第 7 格（`| 名称 | 硬件 | 核/内存 | 磁盘 | 系统 | 网络 | 角色 | 备注 |`）
            if len(cells) > 6:
                role = cells[6].strip()
                if role and role not in rec['declared_roles']:
                    rec['declared_roles'].append(role[:40])
    return out


def machine_id_agreement(ids):
    """两处 machine-id 声明是否一致。

    ⚠ 一处可能被截断（MD 里写 `f0bdb31f…`）—— **前缀相容不算矛盾**。
    返回 `(verdict, detail)`：`CONSISTENT` / `CONFLICT` / `SINGLE` / `UNKNOWN`。
    """
    vals = [(i.get('source'), i.get('value')) for i in ids or []
            if i.get('value')]
    if not vals:
        return 'UNKNOWN', '没有 machine-id 声明'
    if len(vals) == 1:
        return 'SINGLE', '%s 声明了 machine-id' % vals[0][0]
    base = vals[0][1].lower()
    for src, val in vals[1:]:
        v = val.lower()
        if not (base.startswith(v) or v.startswith(base)):
            return 'CONFLICT', '%s=%s vs %s=%s' % (vals[0][0], vals[0][1],
                                                   src, val)
    return 'CONSISTENT', ' / '.join('%s=%s' % (s, v) for s, v in vals)


def registry_drift(pool, assets, targets):
    """**声明之间**的自相矛盾（离线可判）—— 这是 CI 唯一能判的那一类。

    ⚠ 只判「声明**自相矛盾**」，**不判「尚未完成」**——
    「bot 池还没接线」是 §4.5 的**结论**，「逐机身份还没连线」是**已登记的缺口**
    （`assets.json` 的 `role` 字段自己就写着「尚未确认」）。
    把这两类判红就是**假红**，会把门禁训练成噪声。
    ⇒ 矛盾进 `drift`，缺口进 `gaps`，两者分开报。
    """
    drift = []
    gaps = []
    seen_ip = {}
    seen_host = {}
    for b in pool['bots']:
        ip, host = b.get('ip'), b.get('hostname')
        if not ip or not host:
            drift.append({'kind': 'incomplete_bot_entry',
                          'detail': 'bot 池条目缺 ip/hostname: %s' % b})
            continue
        if ip in seen_ip:
            drift.append({'kind': 'duplicate_bot_ip', 'detail': ip})
        seen_ip[ip] = host
        if host in seen_host:
            drift.append({'kind': 'duplicate_bot_hostname', 'detail': host})
        seen_host[host] = ip
    seen_target = {}
    for t in targets['targets']:
        key = (t.get('host') or '').lower()
        if key in seen_target:
            drift.append({'kind': 'duplicate_dispatch_target',
                          'detail': t.get('host')})
        seen_target[key] = t.get('name')
    # ⚠ 跨注册表的「同一台机器对不上」判据**搬到了 `audit_anchors`**：
    #   `config/assets.json` **禁止**出现 IPv4（`fleet_observe.registry_errors`）
    #   ⇒ 原来那条「同 IP 不同 hostname」**永远不会触发**（死代码，§5.40 已删）；
    #   真正可判的跨注册表身份对账用**物理身份**做。
    # 缺口（**不判红**）：第二份注册表声明了同一池，但逐机连不上
    if assets.get('link') == 'POOL_LEVEL_ONLY' and assets.get('assets'):
        gaps.append({'kind': 'pool_level_link_only',
                     'detail': '%s 的 %d 条资产声明指向 %s，但逐机无连线字段'
                               % (assets.get('source'), len(assets['assets']),
                                  pool.get('source'))})
    return drift, gaps


# ── 实测侧 ───────────────────────────────────────────────────────────

def run_measure(ips, port, ssh_alias=None, timeout=120):
    """在**测量宿主**上跑那段固定只读测量脚本。

    ⚠ 走 ssh 是因为 **mini 到 `192.168.77.0/24` 全不通**（实测 timeout），
    而 MBP 经 `en8` 全通 —— 派工端本来就必须在 MBP（§4.5 的结构性约束）。

    本机与 ssh 走**同一段脚本**（stdin 喂入）—— 测量逻辑只有一份，
    不会因为「本地版和远端版不一样」而对不上。
    """
    if not ips:
        return {'measured': False, 'error': '没有可测的 bot IP', 'results': []}
    script = MEASURE_SCRIPT.replace('__IPS__', json.dumps(list(ips))) \
                           .replace('__PORT__', str(int(port)))
    if ssh_alias:
        cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8',
               ssh_alias, 'python3', '-']
    else:
        cmd = [sys.executable, '-']
    try:
        proc = _br.run_compat(cmd, input=script, capture_output=True,
                              text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return {'measured': False, 'error': '测量失败: %s' % exc, 'results': []}
    out = (proc.stdout or '').strip()
    if proc.returncode != 0 or not out:
        return {'measured': False,
                'error': '测量脚本失败 rc=%s stderr=%s'
                         % (proc.returncode, (proc.stderr or '').strip()[:200]),
                'results': []}
    try:
        results = json.loads(out.splitlines()[-1])
    except ValueError as exc:
        return {'measured': False, 'error': '解析测量输出失败: %s' % exc,
                'results': []}
    return {'measured': True, 'error': None, 'results': results,
            'host': ssh_alias or 'localhost'}


def probe_machine_id(ip, timeout=8, identity=None):
    """**可选**：SSH 进 bot 只读 `/etc/machine-id` —— 逐机身份的地面真值。

    只读一条 `cat`，不写不改。通道断时返回 `channel_closed` ——
    **读不到 ≠ 没有**，两个层级分开报。

    ⚠ **必须用对 identity**（§5.39 实测订正）：单位实验网用的是
    **`~/.ssh/id_ed25519_um870`**（仅存 MBP）。不指定 key 时 ssh 用**默认 key**
    ⇒ `Permission denied (publickey,password)` ⇒ **看起来像「通道断了」**，
    其实是**测法问题**（本轮实测：换成 um870 key 后 bot-01…05 **直连全通**）。
    """
    cmd = ['ssh', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=accept-new',
           '-o', 'ConnectTimeout=5']
    key = os.path.expanduser(identity) if identity else None
    if key and os.path.isfile(key):
        cmd += ['-i', key]
    cmd += ['root@%s' % ip, 'cat /etc/machine-id']
    try:
        proc = _br.run_compat(cmd, capture_output=True, text=True,
                              timeout=timeout)
    except (OSError, subprocess.SubprocessError) as exc:
        return {'state': 'ERROR', 'machine_id': None, 'detail': str(exc)[:120]}
    if proc.returncode != 0:
        err = (proc.stderr or '').strip()
        if 'Permission denied' in err:
            return {'state': 'CHANNEL_CLOSED', 'machine_id': None,
                    'detail': 'Permission denied（登录通道断）'}
        if 'timed out' in err.lower():
            return {'state': 'UNREACHABLE', 'machine_id': None,
                    'detail': 'ssh 超时'}
        return {'state': 'ERROR', 'machine_id': None, 'detail': err[:120]}
    mid = (proc.stdout or '').strip()
    return {'state': 'READ' if mid else 'EMPTY', 'machine_id': mid or None,
            'detail': None}


def classify(rec):
    """把一条 bot 读数归成**互斥**的状态。"""
    tcp = rec.get('tcp')
    health = rec.get('health')
    if not tcp:
        return 'NOT_MEASURED'
    if tcp == 'OPEN':
        if isinstance(health, dict) and health.get('ok') is True:
            return 'LISTENING'
        return 'OPEN_BUT_UNHEALTHY'
    if tcp == 'REFUSED':
        return 'REFUSED'
    if tcp == 'TIMEOUT':
        return 'UNREACHABLE'
    return 'ERROR:%s' % tcp


def extract_worker_id(rec):
    health = rec.get('health')
    if isinstance(health, dict):
        return health.get('worker_id')
    return None


def extract_total(rec):
    """`/metrics` 里的工单总数 —— **读不到就是 None（不是 0）**。"""
    metrics = rec.get('metrics')
    if isinstance(metrics, dict):
        inner = metrics.get('metrics')
        if isinstance(inner, dict) and 'total' in inner:
            return inner.get('total')
    return None


def extract_protocol(rec):
    health = rec.get('health')
    if isinstance(health, dict):
        return health.get('protocol')
    return None


def measured_state(state):
    """worker 状态 → 「这台机现在是什么状态」。

    ⚠ `REFUSED` ＝ **机器在、端口没服务**；它**证明不了机器没装**。
    """
    return {
        'LISTENING': 'RUNNING',
        'REFUSED': 'PORT_CLOSED',
        'UNREACHABLE': 'UNREACHABLE',
        'OPEN_BUT_UNHEALTHY': 'UNHEALTHY',
    }.get(state, 'NOT_MEASURED')


def cross_check(declared_state, mstate):
    """声明 vs 实测 —— **三种结论，不是一个「对/错」**。

    * `CONSISTENT` —— 两边说得通
    * `DRIFT` —— 两边**真的对不上**（要修）
    * `UNDECIDED` —— 两边**都对，但都不足以定性**
      （典型：声明「未盘点」＋ 实测「端口关」⇒ 分不清「没装」还是「装了没起」）
    """
    if mstate == 'NOT_MEASURED':
        return 'NOT_MEASURED'
    if declared_state == 'UNKNOWN':
        return 'UNDECIDED'
    if declared_state == 'INSTALLED_VERIFIED':
        return 'CONSISTENT' if mstate == 'RUNNING' else 'DRIFT'
    # 声明「未盘点」
    if mstate == 'RUNNING':
        return 'DRIFT'
    return 'UNDECIDED'


# ── 汇总 ─────────────────────────────────────────────────────────────

def audit(root, mode='offline', ssh_alias=None, workspace=DEFAULT_WORKSPACE,
          port=DEFAULT_BOT_PORT, expected_protocol=EXPECTED_PROTOCOL,
          probe_ssh=False, identity=None):
    pool = load_bot_pool(root)
    assets = load_asset_links(root)
    targets = read_dispatch_targets(root)
    inventory = read_declared_inventory(root)
    drift, gaps = registry_drift(pool, assets, targets)

    # 机器锚点（§5.40）—— 离线可判：只比三份**声明**之间是否自相矛盾
    anchors = load_anchors(root)
    fleet = load_fleet_nodes(root)
    if anchors.get('state') == 'READ':
        a_drift, a_gaps, a_rows = audit_anchors(anchors.get('anchors') or [],
                                                 fleet.get('nodes') or [],
                                                 assets)
    else:
        # ⚠ **锚点表读不到 ⇒ 逐机身份不可判** —— 报**一条**，不刷 N 条「没锚点」
        a_drift, a_rows = [], []
        a_gaps = [{'kind': 'anchor_table_unreadable',
                   'detail': '机器锚点表 %s（%s）⇒ 逐机身份**不可判**，'
                             '**不是**「没有锚点」'
                             % (anchors.get('state'), anchors.get('error'))}]
    drift.extend(a_drift)
    gaps.extend(a_gaps)

    # ④ 锚点表的「未锚定」清单必须**覆盖全表** —— 漏登记的机器 = 静默缺口
    declared_na = set()
    for item in (anchors.get('not_anchored') or []):
        if isinstance(item, dict):
            declared_na.update(item.get('asset_ids') or [])
        elif isinstance(item, str):
            declared_na.add(item)
    anchored_ids = {r.get('asset_id') for r in a_rows if r.get('asset_id')}
    for asset_id in (assets.get('by_id') or {}):
        if asset_id and asset_id not in anchored_ids and asset_id not in declared_na:
            gaps.append({'kind': 'unanchored_not_declared',
                         'detail': '%s 既没有锚点，也没被列进未锚定清单' % asset_id})

    bot_ips = [b['ip'] for b in pool['bots'] if b.get('ip')]
    target_ips = {t['ip'] for t in targets['targets']}
    bot_target_names = sorted(t['name'] for t in targets['targets']
                              if t['ip'] in set(bot_ips))
    unwired = bool(targets.get('target_count')) and not bot_target_names
    # ⚠⚠⚥⚠▣⚠▣ **§5.86：「闲置算力」那行的可复现口径** ——
    #   ⚠ **「闲置」必须能被机器重算**，而散文里的「load 0.00–0.16」是时变的
    #   ⇒ ⇒ ⚠ **所以口径收窄成【池里声明了、但没有任何派工目标点名的 bot 数】**
    #   ⇒ ⇒ ⚠ **那是纯本地事实**（`ops_config.json` ＋ `daily_jobs.sh`）
    #   ⇒ ⇒ ⚠ **不依赖任何远端读数** ⇒ ⇒ **离线也能算** ✓
    #   ⚠⚠⚥ **必须按【去重后的 IP 集合】算** ——
    #   ⚠ **同一个 bot 被两个目标点名时，按目标数算会多减**
    targeted_bot_ips = {ip for ip in bot_ips if ip in target_ips}
    idle_declared_bots = len(pool['bots']) - len(targeted_bot_ips)

    measured = {'measured': False,
                'error': '离线模式：不发任何网络请求',
                'results': [], 'host': None}
    if mode == 'fleet':
        measured = run_measure(bot_ips, port, ssh_alias)
    by_ip = {r.get('ip'): r for r in measured.get('results') or []}

    bots = []
    for b in pool['bots']:
        ip = b.get('ip')
        host = b.get('hostname')
        rec = by_ip.get(ip, {'ip': ip, 'tcp': None, 'health': None,
                             'metrics': None})
        state = classify(rec)
        worker_id = extract_worker_id(rec)
        protocol = extract_protocol(rec)
        total = extract_total(rec)
        identity_ok = None
        if worker_id is not None:
            identity_ok = (worker_id == host)
        protocol_ok = None
        if protocol is not None:
            protocol_ok = (protocol == expected_protocol)
        decl = inventory['by_host'].get(host, {})
        mstate = measured_state(state)
        mid_verdict, mid_detail = machine_id_agreement(decl.get('machine_ids'))
        item = {
            'ip': ip,
            'declared_hostname': host,
            'worker_id': worker_id,
            'identity_ok': identity_ok,
            'protocol': protocol,
            'protocol_ok': protocol_ok,
            'state': state,
            'measured_state': mstate,
            'declared_state': decl.get('declared_state', 'UNKNOWN'),
            'declared_state_text': decl.get('declared_state_text', ''),
            'declared_roles': decl.get('declared_roles', []),
            'declared_machine_ids': decl.get('machine_ids', []),
            'machine_id_agreement': mid_verdict,
            'machine_id_detail': mid_detail,
            'jobs_total': total,
            # **读不到 vs 真的是 0** —— 必须分开
            'jobs_observed': total is not None,
            'uptime_seconds': (rec.get('health') or {}).get('uptime_seconds')
            if isinstance(rec.get('health'), dict) else None,
            'health_error': rec.get('health', {}).get('_error')
            if isinstance(rec.get('health'), dict) else None,
            'cross_check': cross_check(decl.get('declared_state', 'UNKNOWN'),
                                       mstate),
        }
        if probe_ssh and mode == 'fleet' and ip:
            item['machine_id_probe'] = probe_machine_id(ip, identity=identity)
        bots.append(item)

    listening = [b for b in bots if b['state'] == 'LISTENING']
    refused = [b for b in bots if b['state'] == 'REFUSED']
    unreachable = [b for b in bots if b['state'] == 'UNREACHABLE']
    unhealthy = [b for b in bots if b['state'] == 'OPEN_BUT_UNHEALTHY']
    not_measured = [b for b in bots if b['state'] == 'NOT_MEASURED']
    identity_bad = [b for b in bots if b['identity_ok'] is False]
    protocol_bad = [b for b in bots if b['protocol_ok'] is False]
    cross_bad = [b for b in bots if b['cross_check'] == 'DRIFT']
    cross_undecided = [b for b in bots if b['cross_check'] == 'UNDECIDED']
    observed = [b for b in bots if b['jobs_observed']]
    probed = [b for b in bots if b['state'] != 'NOT_MEASURED']
    # 两处声明的 machine-id 互相对不上 —— **真矛盾**，并入 drift
    mid_conflicts = [b for b in bots if b['machine_id_agreement'] == 'CONFLICT']
    for b in mid_conflicts:
        drift.append({'kind': 'machine_id_conflict',
                      'detail': '%s: %s' % (b['declared_hostname'],
                                            b['machine_id_detail'])})
    # **只有真读到 /metrics 才有工单总数** —— 一个都没读到就是 None（不是 0）
    jobs_total = sum(b['jobs_total'] for b in observed) if observed else None

    if mode == 'offline':
        verdict = 'OFFLINE_ONLY'
    elif not measured.get('measured'):
        verdict = 'NOT_MEASURED'
    elif probed and len(unreachable) == len(probed):
        # **全部不可达 ＝ 这台机器不在 bot 网段上**（实测 mini 到
        # 192.168.77.0/24 全 timeout）—— 这是**宿主选错**，
        # 不是「bot 全坏了」。混成一个判定会让人去追不存在的故障。
        verdict = 'NETWORK_UNREACHABLE'
    elif not listening and not refused:
        verdict = 'NO_RESPONSE'
    elif (refused or unreachable or unhealthy or identity_bad
          or protocol_bad or cross_bad):
        verdict = 'DRIFTED'
    else:
        verdict = 'OK'

    protocol_client = find_protocol_client(workspace)
    token_coverage = audit_token_coverage(root, len(pool['bots']))
    out = {
        'generated_at': _now(),
        'root': root,
        'mode': mode,
        'ssh_alias': ssh_alias,
        'workspace': workspace,
        'expected_protocol': expected_protocol,
        'bot_pool': pool,
        'asset_links': assets,
        'machine_anchors': {
            'source': anchors.get('source'),
            'state': anchors.get('state'),
            'error': anchors.get('error'),
            'count': anchors.get('count'),
            'measured_at': anchors.get('measured_at'),
            'rows': a_rows,
            'not_anchored': anchors.get('not_anchored') or [],
            'fleet_state': fleet.get('state'),
            'fleet_count': fleet.get('count'),
        },
        'dispatch_targets': targets,
        'bot_target_names': bot_target_names,
        'dispatcher_code': find_dispatcher_code(workspace),
        'protocol_client': protocol_client,
        'token_coverage': token_coverage,
        'declared_inventory': inventory,
        'measured': measured.get('measured'),
        'measured_host': measured.get('host'),
        'measure_error': measured.get('error'),
        'bots': bots,
        'registry_drift': drift,
        'registry_gaps': gaps,
        'summary': {
            'bots_declared': bots_declared_count(pool),
            'bots_probed': len(bots) - len(not_measured),
            'bots_listening': len(listening),
            'bots_refused': len(refused),
            'bots_unreachable': len(unreachable),
            'bots_unhealthy': len(unhealthy),
            'bots_not_measured': len(not_measured),
            'identity_checked': sum(1 for b in bots
                                    if b['identity_ok'] is not None),
            'identity_mismatch': len(identity_bad),
            'protocol_mismatch': len(protocol_bad),
            'cross_check_drift': len(cross_bad),
            'cross_check_undecided': len(cross_undecided),
            'machine_id_conflict': len(mid_conflicts),
            'dispatch_targets': targets.get('target_count'),
            'bot_dispatch_targets': len(bot_target_names),
            # ⚠⚠⚥ **§5.86：「闲置算力」的可复现折计数**（§5.83「清单型判据要先折成计数」）
            'idle_declared_bots': idle_declared_bots,
            'targeted_declared_bots': len(targeted_bot_ips),
            'jobs_bots_observed': len(observed),
            'jobs_bots_unobserved': len(bots) - len(observed),
            'jobs_total_known': jobs_total,
            'asset_link': assets.get('link'),
            'asset_entries': len(assets.get('assets') or []),
            'anchors_declared': anchors.get('count'),
            'anchors_state': anchors.get('state'),
            'anchors_conflict': sum(1 for r in a_rows
                                    if r.get('verdict') == 'CONFLICT'),
            'anchors_gap': len(a_gaps),
            'registry_drift': len(drift),
            'registry_gaps': len(gaps),
            'worker_down': bool(refused or unreachable or unhealthy),
            'identity_mismatch_flag': bool(identity_bad),
            'dispatch_unwired': unwired,
            'protocol_client_exists': (
                True if protocol_client.get('verdict') == 'CLIENT_EXISTS'
                else (False if protocol_client.get('verdict') == 'NO_CLIENT'
                      else None)),
            'protocol_client_scanned': protocol_client.get('scanned_files'),
            'token_coverage': token_coverage.get('verdict'),
            'fleet_token_gap': token_coverage.get('fleet_token_gap'),
            'verdict': verdict,
        },
    }
    return out


def render(data):
    s = data['summary']
    lines = []
    lines.append('bot 派工端现状（只读 · %s）—— §4.5 的第一个读数'
                 % ('离线声明对账' if data['mode'] == 'offline'
                    else '舰队实测'))
    lines.append(f"  权威清单: {data['bot_pool'].get('source')}"
                 f" → 声明 {s['bots_declared']} 台")
    lines.append(f"  派工目标: {s['dispatch_targets']} 个"
                 f"（其中 **bot {s['bot_dispatch_targets']} 个**）"
                 f"  来源 {data['dispatch_targets'].get('source')}")
    # ⚠⚠⚥⚠▣⚠▣ **§5.86：「闲置算力」的可复现折计数** ——
    #   ⚠ **口径只算「没被任何派工目标点名」**（⚠ **负载是时变的，不进这个数**）
    lines.append(f"  闲置（声明了但没被派工目标点名）: **{s['idle_declared_bots']}** 台"
                 f"（声明 {s['bots_declared']} 台 · 被点名 {s['targeted_declared_bots']} 台）"
                 f" ⇒ ⚠ **这 {s['idle_declared_bots']} 台的算力当前没有出口**")
    if data['bot_target_names']:
        lines.append('    目标名: ' + ', '.join(data['bot_target_names']))
    lines.append(f"  派工器代码: {data['dispatcher_code'] or '**没找到**'}")
    pc = data.get('protocol_client') or {}
    if pc.get('verdict') == 'NO_CLIENT':
        lines.append('    ⚠ **找不到讲 `%s` 的客户端代码**'
                     '（扫了 %s 个代码文件）'
                     % (pc.get('protocol'), pc.get('scanned_files')))
        if data.get('dispatcher_code'):
            lines.append('    ⚠ 上面那个 `dispatcher.py` 讲的是 **compute_mesh**，'
                         '**与 bot 池的 `%s` 不是同一个协议**'
                         % pc.get('protocol'))
    elif pc.get('verdict') == 'CLIENT_EXISTS':
        lines.append('    ✓ 讲 `%s` 的客户端代码: %s'
                     % (pc.get('protocol'),
                        ' · '.join(os.path.basename(h)
                                  for h in (pc.get('hits') or [])[:3])))
    else:
        lines.append('    ⚠ 客户端代码 **不可判** —— %s'
                     % (pc.get('detail') or pc.get('verdict')))
    tc = data.get('token_coverage') or {}
    lines.append('  身份(token): **%s** —— %s' % (tc.get('verdict'),
                                                     tc.get('detail')))
    if tc.get('fleet_token_gap') is not None:
        lines.append('    ⚠ 舰队 %s 台，worker token 只有 %s 个 ⇒ 缺口 %s'
                     % (tc.get('fleet_size'),
                        len(tc.get('token_files') or []),
                        tc.get('fleet_token_gap')))
    lines.append(f"  第二份注册表: {data['asset_links'].get('source')}"
                 f" → {s['asset_entries']} 条指向该池，"
                 f"连线强度 **{s['asset_link']}**")
    ma = data.get('machine_anchors') or {}
    if ma.get('state') == 'READ':
        lines.append(f"  机器锚点表: {ma.get('source')} → "
                     f"**{ma.get('count')} 条**锚点"
                     f"（实测于 {ma.get('measured_at')}）"
                     f"  矛盾 {s['anchors_conflict']} 条"
                     f"  缺口 {s['anchors_gap']} 条")
    else:
        lines.append(f"  机器锚点表: ⚠ **{ma.get('state')}**"
                     f"（{ma.get('error') or '读不到'}）—— **不可判**"
                     f"，不是「没有锚点」")
    if data['mode'] == 'offline':
        lines.append('  ⚠ 离线模式：**未测**舰队（不发网络请求）'
                     '—— 这是有意为之，CI 上没有 bot 网段')
    else:
        lines.append(f"  实测（从 {data['measured_host']} 发起）:"
                     if data['measured'] else
                     f"  ⚠ 舰队**未测**：{data['measure_error']}")
        if data['measured']:
            lines.append('    ' + '  '.join(
                f"{b['ip'].rsplit('.', 1)[-1]}={b['state']}"
                for b in data['bots']))
            lines.append('    ' + '  '.join(
                f"{b['ip'].rsplit('.', 1)[-1]}:id={b['worker_id'] or '—'}"
                f" jobs={b['jobs_total'] if b['jobs_observed'] else '读不到'}"
                for b in data['bots']))
    lines.append(f"  worker 在监听: {s['bots_listening']} 台"
                 f"  端口拒连: {s['bots_refused']} 台"
                 f"  不可达: {s['bots_unreachable']} 台"
                 f"  未测: {s['bots_not_measured']} 台")
    lines.append(f"  身份不符: {s['identity_mismatch']} 台"
                 f"  协议不符: {s['protocol_mismatch']} 台"
                 f"  声明/实测矛盾: {s['cross_check_drift']} 台"
                 f"  声明/实测无法定性: {s['cross_check_undecided']} 台"
                 f"  machine-id 声明冲突: {s['machine_id_conflict']} 台")
    for b in data['bots']:
        # 离线模式下 NOT_MEASURED 是**设计如此**，逐台列 ⚠ 是噪声
        if b['state'] != 'LISTENING' and not (
                b['state'] == 'NOT_MEASURED' and data['mode'] == 'offline'):
            lines.append(f"    ⚠ {b['ip']} ({b['declared_hostname']})"
                         f" = {b['state']}"
                         f"  声明={b['declared_state']}"
                         f" → {b['cross_check']}")
        if b['identity_ok'] is False:
            lines.append(f"    ⚠ {b['ip']} 身份不符：注册表 "
                         f"{b['declared_hostname']} vs worker 自报 "
                         f"{b['worker_id']}")
        if b['protocol_ok'] is False:
            lines.append(f"    ⚠ {b['ip']} 协议不符：{b['protocol']}")
        if b['cross_check'] == 'DRIFT':
            lines.append(f"    ⚠ {b['ip']} **声明与实测矛盾**："
                         f"声明 {b['declared_state']}"
                         f"（{b['declared_state_text'][:40]}）"
                         f" vs 实测 {b['measured_state']}")
        if b['machine_id_agreement'] == 'CONFLICT':
            lines.append(f"    ⚠ {b['ip']} machine-id 声明打架："
                         f"{b['machine_id_detail']}")
        probe = b.get('machine_id_probe')
        if probe:
            lines.append(f"    · {b['ip']} machine-id 实读：{probe['state']}"
                         f"（{probe.get('machine_id') or probe.get('detail')}）")
    if s['jobs_total_known'] is None:
        lines.append('  派工工单总数: **未测**'
                     f"（读到 /metrics 的 bot：{s['jobs_bots_observed']} 台）")
    else:
        lines.append(f"  派工工单总数: {s['jobs_total_known']}"
                     f"（读到 /metrics 的 bot {s['jobs_bots_observed']} 台，"
                     f"读不到 {s['jobs_bots_unobserved']} 台 —— "
                     f"**读不到的不计入**）")
    if s['bot_dispatch_targets'] == 0 and s['dispatch_targets']:
        lines.append('    ⚠ **派工目标里一个 bot 都没有** —— '
                     'bot 池从未被派过工（不是「派了但失败」）')
    if s['jobs_total_known'] == 0 and s['jobs_bots_observed']:
        lines.append('    ⚠ 读到的 bot **工单数全是 0** —— '
                     '协议在跑，但从来没接过工')
    if data['registry_drift']:
        lines.append(f"  声明自相矛盾: {len(data['registry_drift'])} 处")
        for d in data['registry_drift']:
            lines.append(f"    ⚠ {d['kind']}: {d['detail']}")
    if data['registry_gaps']:
        lines.append(f"  已知缺口（**不判红**）: {len(data['registry_gaps'])} 处")
        for g in data['registry_gaps']:
            lines.append(f"    ○ {g['kind']}: {g['detail']}")
    verdict = {'OK': '✓ 无异常', 'DRIFTED': '**有异常**',
               'OFFLINE_ONLY': '○ 离线模式（未测舰队）',
               'NOT_MEASURED': '○ 舰队未测',
               'NETWORK_UNREACHABLE': '**这台机器不在 bot 网段上**'
                                     '（宿主选错，不是 bot 坏了）',
               'NO_RESPONSE': '**一支都没应答**'}.get(s['verdict'],
                                                      s['verdict'])
    lines.append(f"  判定: {verdict}")
    lines.extend(_dvm.render_declared_section(data.get('declared_vs_measured'),
        '方案声明 vs 本机读数（§5.85）'))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='bot 派工端只读探针')
    ap.add_argument('--root', default=DEFAULT_ROOT, help='仓库根目录')
    ap.add_argument('--mode', choices=('offline', 'fleet'), default='offline',
                    help='offline=只读本机声明（CI）；fleet=加测 bot 舰队')
    ap.add_argument('--ssh', default=None,
                    help='派工端宿主别名（如 mbp）—— 经它发起舰队测量')
    ap.add_argument('--identity', default=DEFAULT_IDENTITY,
                    help='SSH identity 文件（读 machine-id 用；仅 MBP 有）')
    ap.add_argument('--probe-ssh', action='store_true',
                    help='追加 SSH 进 bot 只读 /etc/machine-id（逐机身份地面真值）')
    ap.add_argument('--workspace', default=DEFAULT_WORKSPACE,
                    help='omostation 工作区（用于推导派工器代码路径）')
    ap.add_argument('--port', type=int, default=DEFAULT_BOT_PORT)
    ap.add_argument('--expected-protocol', default=EXPECTED_PROTOCOL)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-registry-drift', action='store_true',
                    help='声明之间自相矛盾时退出码 2（CI 用）')
    ap.add_argument('--fail-on-worker-down', action='store_true',
                    help='有 bot 的 worker 未监听时退出码 7')
    ap.add_argument('--fail-on-identity-mismatch', action='store_true',
                    help='worker 身份/协议与注册表对不上时退出码 8')
    ap.add_argument('--fail-on-unwired-dispatch', action='store_true',
                    help='bot 池未接入派工目标时退出码 9')
    ap.add_argument('--fail-on-declaration-drift', action='store_true',
                    help='本机专属声明漂移时退出码 10')
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：方案文档路径【可注入】** ——
    #   ⚠ **默认指向本仓的方案文档**（§5.84 的唯一真源）
    #   ⇒ ⇒ ✅ **可注入 ⇒ CI hermetic**（合成夹具不用碰真文档）
    ap.add_argument('--plan-doc', default=None,
                    help='方案文档路径（默认本仓 docs/2026-10-22-GLOBAL-ITERATION-PLAN.md）')
    args = ap.parse_args(argv)

    data = audit(args.root, args.mode, args.ssh, args.workspace, args.port,
                 args.expected_protocol, args.probe_ssh, args.identity)
    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    plan_doc = os.path.abspath(os.path.expanduser(
        args.plan_doc or _dvm.default_plan_path()))
    data['provenance'] = provenance()
    # ⚠⚠⚥⚠▣⚠▣ **§5.85：第 14 面（「方案声明 vs 本机读数」）接上本探针** ——
    #   ⚠ **比较逻辑在共享实现里**（`scripts/_declared_vs_measured.py`）
    #   ⇒ ⇒ ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
    #   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
    #   ⚠⚠⚥⚠▣⚠▣ **判定只进报告层，不进退出码** —— ⚠ **CI 上的读数必然与本机不同**
    #   ⇒ ⇒ ⚠ **拿它当门禁就是恒红**（§7 表头明写）
    data['declared_vs_measured'] = declared_section(data, plan_doc)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))

    s = data['summary']
    if args.fail_on_registry_drift and data['registry_drift']:
        for d in data['registry_drift']:
            print(f"声明漂移: {d['kind']}: {d['detail']}", file=sys.stderr)
        return 2
    if args.fail_on_worker_down and s['worker_down']:
        for b in data['bots']:
            if b['state'] != 'LISTENING':
                print(f"worker 未监听: {b['ip']} ({b['declared_hostname']})"
                      f" = {b['state']}", file=sys.stderr)
        return 7
    if args.fail_on_identity_mismatch and (
            s['identity_mismatch_flag'] or s['protocol_mismatch']):
        for b in data['bots']:
            if b['identity_ok'] is False:
                print(f"身份不符: {b['ip']} 注册表 {b['declared_hostname']}"
                      f" vs worker 自报 {b['worker_id']}", file=sys.stderr)
            if b['protocol_ok'] is False:
                print(f"协议不符: {b['ip']} {b['protocol']}", file=sys.stderr)
        return 8
    if args.fail_on_unwired_dispatch and s['dispatch_unwired']:
        print("bot 池未接入派工目标（daily_jobs.sh 的派工目标里没有 bot）",
              file=sys.stderr)
        return 9
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            data.get('declared_vs_measured')):
        print('本机声明漂移: %s' % data['declared_vs_measured'].get('detail'),
              file=sys.stderr)
        return 10
    return 0


if __name__ == '__main__':
    sys.exit(main())
