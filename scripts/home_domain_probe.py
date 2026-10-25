#!/usr/bin/env python3
"""家庭域只读探针：回答「`home-agent` 这条线今天是什么状态」。

**这是 §4.10 家庭域角度的第一个读数** —— 该角度此前**一个读数都没有**：
方案的「适用范围」明确列了 `home-agent`（家庭域），但九个角度、五个 bet、
三个波次里**都没有它**；它的知识面被 `kems_pipeline_probe` 覆盖到了，
**建设面与设备面则完全没人看**。

本探针只看**接线**那三面，**不重复**知识面的读数：

| 读数 | 问什么 | 为什么不是「读不到」 |
|---|---|---|
| **仓库与版本控制** | `home-agent` 仓在不在版本控制下？ | 目录不存在 ⇒ 不可判；**存在但没有 `.git`** ⇒ **真 0 个版本历史** |
| **报告新鲜度** | 交付状态文档停更几天了？ | 没有报告 ⇒ 不可判；有 ⇒ 按 mtime 算停更天数 |
| **地址一致性** | 代码里的 HA 地址 ＝ 文档里的地址吗？ | 地址**从源码推导**，不写死 |
| **家庭域调度数** | 本机有没有调度在跑家庭域的东西？ | crontab/launchd **可注入** ⇒ CI 可 hermetic 跑 |
| **知识面占比** | `_knowledge` 占家庭域多少体积？近 N 天动过几个文件？ | 目录不存在 ⇒ 不可判 |
| **设备可达性** | HA 盒子还在不在？ | ⚠ **必须带对照组** —— 否则「读不到」与「设备死」分不开 |

## ⚠ 设备可达性为什么必须带对照组

家庭 LAN 的网关与 NAS **在线**时，HA 盒子连不上 ⇒ 这是**设备真的离线**；
若连网关都连不上 ⇒ 说明**本机不在家庭网段**（mini 在单位实验网/家之间会这样），
此时**「连不上」证明不了设备死** ⇒ 判定必须是 `HOST_UNREACHABLE`，
**不能**报 `DEVICE_OFFLINE`。

对照地址**从权威盘点报告推导**（`reports/HOME-INVENTORY-20261020.md`），
**不写死 IP**；且只探测**该文档已登记的已知邻居**，
**不做全网段扫描**（守住该文档自己声明的红线）。

## 只读

* 只读文件、只做 TCP connect、只发一次**不带认证**的 HTTP GET；
* **不写任何文件**、**不执行被检查的脚本**（`ha_health.py` 只**读源码**，
  绝不 import —— 它的模块级行为不在本探针的授权范围内）；
* **不扫全网段**、不猜密码、不取凭据、**不打印任何响应正文**；
* 家庭域授权**独立于单位实验网**（不变量 ④）—— 本探针只碰家庭域自己的东西。

用法：
    python3 scripts/home_domain_probe.py                      # 离线声明对账（CI 用）
    python3 scripts/home_domain_probe.py --mode reachability   # 追加设备可达性（带对照组）
    python3 scripts/home_domain_probe.py --json
    python3 scripts/home_domain_probe.py --fail-on-unwired     # 退出码 2

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-unwired` 且家庭域**没有任何一条接线**（无版本控制 / 无调度 / 设备不可达）。
3 = `--fail-on-declaration-drift` 且本机专属的方案声明与读数不一致。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import socket
import sys
import urllib.error
import urllib.request
# ⚠⚠⚠ **读数必须自带出处**（§5.62）—— 测量时刻 + 机器身份。
#   ① `measured_from` 这个键名**只许是时间戳**（本仓一度有 4 处塞的是主机名
#      ⇒ 而文档机检把同一个键名当**日期**用 ⇒ **同名不同义**）。
#   ② `machine_id` **必须含机器区分位**（`uname().node`）——
#      只用 OS 三字段的话，mini 与 MBP 上**逐字相同** ⇒ 跨机配对会把两机认成一机。
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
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
    # ⚠⚠⚥ **§7「家庭域接线度」那行** ——
    #   ⚠⚠⚥ **权威口径＝「接线」三面**（版本控制 / 调度 / 设备）（§5.30 · §4.10）
    #   ⇒ ⇒ ⚠ **分子分母都要声明**（⚠ **「0 / 3」少一半就说不清了**）
    'home.wired_lines': ('summary', 'wired_lines'),
    'home.wired_total': ('summary', 'wired_total'),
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
        {'summary': data.get('summary') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)


DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_HOME_AGENT = os.path.expanduser('~/Project/home-agent')
DEFAULT_FAMILY_DOC = os.path.expanduser('~/Documents/@家庭生活')
DEFAULT_INVENTORY = 'reports/HOME-INVENTORY-20261020.md'

# `ha_health.py` 里声明的地址 —— **从源码推导**，不写死
HA_ORIGIN_RE = re.compile(r'HA_ORIGIN\s*=\s*[\'"](https?://[^\'"]+)[\'"]')
# 私网 IP（只用于「文档里出现了哪些地址」的统计）
IPV4_RE = re.compile(r'\b(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})\b')


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _read(path):
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


def _stat(path):
    try:
        return os.stat(path)
    except OSError:
        return None


def is_private_ip(ip):
    """只认 RFC1918 私网段 —— 公网地址一律不当家庭设备。"""
    try:
        a, b = ip.split('.')[:2]
        a, b = int(a), int(b)
    except (ValueError, AttributeError):
        return False
    if a == 10:
        return True
    if a == 192 and b == 168:
        return True
    if a == 172 and 16 <= b <= 31:
        return True
    return False


# ── ① 仓库与版本控制 ────────────────────────────────────────────────

def audit_repository(home_agent):
    """`home-agent` 仓：存在吗？在版本控制下吗？有多大？

    ⚠ **「目录不存在」与「没有 `.git`」必须分开**：
    前者是**不可判**，后者是**真 0 个版本历史**（改坏了没法回滚）。
    """
    out = {'path': home_agent, 'exists': False, 'version_controlled': False,
           'git_dir': None, 'file_count': None, 'byte_count': None,
           'verdict': 'UNKNOWN', 'detail': ''}
    if not os.path.isdir(home_agent):
        out['verdict'] = 'MISSING'
        out['detail'] = '`home-agent` 目录不存在 ⇒ **不可判**'
        return out
    out['exists'] = True
    git_dir = os.path.join(home_agent, '.git')
    out['git_dir'] = git_dir
    out['version_controlled'] = os.path.exists(git_dir)
    files = 0
    total = 0
    for dirpath, dirnames, filenames in os.walk(home_agent):
        dirnames[:] = [d for d in dirnames
                       if d not in ('__pycache__', '.git', 'node_modules')]
        for fn in filenames:
            st = _stat(os.path.join(dirpath, fn))
            if st is None:
                continue
            files += 1
            total += st.st_size
    out['file_count'] = files
    out['byte_count'] = total
    if out['version_controlled']:
        out['verdict'] = 'VERSION_CONTROLLED'
        out['detail'] = '仓在版本控制下（%s 个文件）' % files
    else:
        out['verdict'] = 'UNTRACKED'
        out['detail'] = ('⚠ **不在版本控制下**（%s 个文件 / %.1f MB）'
                         ' ⇒ **改坏了无法回滚**'
                         % (files, total / 1048576.0))
    return out


# ── ② 报告新鲜度 ────────────────────────────────────────────────────

def audit_reports(home_agent):
    """交付状态报告：多少份？最新那份多旧？

    ⚠ **停更天数**按最新 mtime 算 —— 不是「有没有报告」。
    """
    out = {'reports_dir': None, 'exists': False, 'count': 0,
           'newest': None, 'newest_age_days': None, 'largest_bytes': 0,
           'largest_name': None, 'verdict': 'UNKNOWN', 'detail': ''}
    reports = os.path.join(home_agent, 'reports')
    out['reports_dir'] = reports
    if not os.path.isdir(reports):
        out['verdict'] = 'MISSING'
        out['detail'] = '`reports/` 不存在 ⇒ **不可判**'
        return out
    out['exists'] = True
    newest = None
    count = 0
    for dirpath, dirnames, filenames in os.walk(reports):
        dirnames[:] = [d for d in dirnames if d != '__pycache__']
        for fn in filenames:
            st = _stat(os.path.join(dirpath, fn))
            if st is None:
                continue
            count += 1
            if st.st_size > out['largest_bytes']:
                out['largest_bytes'] = st.st_size
                out['largest_name'] = fn
            if newest is None or st.st_mtime > newest:
                newest = st.st_mtime
    out['count'] = count
    if newest is None:
        out['verdict'] = 'EMPTY'
        out['detail'] = '`reports/` 里**一个文件都没有**'
        return out
    out['newest'] = dt.datetime.fromtimestamp(
        newest, dt.timezone.utc).isoformat(timespec='seconds')
    age_days = (_now() - dt.datetime.fromtimestamp(
        newest, dt.timezone.utc)).total_seconds() / 86400.0
    out['newest_age_days'] = round(age_days, 2)
    if age_days <= 7:
        out['verdict'] = 'FRESH'
        out['detail'] = '%s 份报告，最新 %.1f 天前' % (count, age_days)
    else:
        out['verdict'] = 'STALE'
        out['detail'] = ('⚠ %s 份报告，**最新 %.1f 天前**（停更）'
                         % (count, age_days))
    return out


# ── ③ 地址一致性 ────────────────────────────────────────────────────

def collect_ips(text):
    """文本里出现的私网 IP 计数（**只认私网**，公网不算）。"""
    counts = {}
    for m in IPV4_RE.finditer(text or ''):
        ip = m.group(0)
        parts = ip.split('.')
        if len(parts) != 4:
            continue
        if any(p.isdigit() and int(p) > 255 for p in parts):
            continue
        if not is_private_ip(ip):
            continue
        counts[ip] = counts.get(ip, 0) + 1
    return counts


def audit_address_consistency(home_agent):
    """代码里的 HA 地址 ＝ 文档里的地址吗？

    ⚠ **地址从 `ha_health.py` 源码推导**（不写死）—— 源码读不到 ⇒ **不可判**。
    ⚠ **判据锚定「HA 上下文」**（含该**端口**的行），**不是**「文档里所有私网 IP」——
    文档里本来就会提到网关、AP、NAS 等**别的设备**的地址
    （推广规则第二十四版：锚定声明处，不是「提到它的地方」）。
    ⚠ **「文档里的地址一致」不等于「设备还在」** —— 这是两件事。
    """
    out = {'source_path': None, 'source_address': None, 'source_port': None,
           'doc_addresses': {}, 'ha_context_addresses': {},
           'verdict': 'UNKNOWN', 'detail': ''}
    src = os.path.join(home_agent, 'ha_health.py')
    out['source_path'] = src
    text = _read(src)
    if text is None:
        out['verdict'] = 'NO_SOURCE'
        out['detail'] = '`ha_health.py` 读不到 ⇒ **不可判**'
        return out
    m = HA_ORIGIN_RE.search(text)
    if not m:
        out['verdict'] = 'NO_SOURCE'
        out['detail'] = '源码里**找不到 `HA_ORIGIN`** ⇒ **不可判**'
        return out
    origin = m.group(1)
    out['source_address'] = origin
    hostport = re.sub(r'^https?://', '', origin)
    host = hostport.split(':')[0]
    port = hostport.split(':')[1] if ':' in hostport else None
    out['source_port'] = port

    counts = {}
    context = {}
    anchor = (':%s' % port) if port else None
    for base in ('reports', 'plan'):
        root = os.path.join(home_agent, base)
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d != '__pycache__']
            for fn in filenames:
                if not fn.endswith(('.md', '.txt', '.json', '.yaml', '.yml')):
                    continue
                body = _read(os.path.join(dirpath, fn))
                if not body:
                    continue
                for ip, c in collect_ips(body).items():
                    counts[ip] = counts.get(ip, 0) + c
                if anchor:
                    for line in body.split('\n'):
                        if anchor not in line:
                            continue
                        for ip in collect_ips(line):
                            context[ip] = context.get(ip, 0) + 1
    out['doc_addresses'] = counts
    out['ha_context_addresses'] = context
    if not context:
        out['verdict'] = 'NO_DOC_ADDRESS'
        out['detail'] = ('文档里**没有带该端口的行** ⇒ **不可判**'
                         '（`%s`）' % anchor)
        return out
    if host not in context:
        out['verdict'] = 'MISMATCH'
        out['detail'] = ('代码写的是 `%s`，但**提到该端口的行里没有它**'
                         '（文档在说别的地址：%s）'
                         % (host, ' · '.join(sorted(context))))
    elif len(context) > 1:
        out['verdict'] = 'MULTIPLE'
        out['detail'] = ('提到该端口的行里出现了 %d 个地址（`%s` 之外还有 %s）'
                         % (len(context), host,
                            ' · '.join(k for k in sorted(context) if k != host)))
    else:
        out['verdict'] = 'ALIGNED'
        out['detail'] = ('代码与文档**都只认 `%s`**（%d 处）⇒ 地址**没漂移**'
                         % (host, context[host]))
    return out


# ── ④ 家庭域调度数 ──────────────────────────────────────────────────

HOME_DOMAIN_PATTERNS = ('home-agent', 'home_agent', 'ha_health', 'ha_d1')


def audit_scheduling(home_agent, crontab_file=None, launchd_dir=None):
    """本机有没有调度在跑家庭域的东西？

    ⚠ **特征词从 `home-agent` 仓路径与 HA 地址推导**（不写死关键词），
    并且 crontab / launchd 目录**可注入** ⇒ CI 可 hermetic 跑。
    """
    out = {'crontab_file': crontab_file, 'launchd_dir': launchd_dir,
           'crontab_readable': False, 'launchd_readable': False,
           'crontab_entries': 0, 'launchd_entries': 0, 'total': 0,
           'matched': [], 'verdict': 'UNKNOWN', 'detail': ''}
    patterns = set(HOME_DOMAIN_PATTERNS)
    base = os.path.basename(home_agent.rstrip('/'))
    if base:
        patterns.add(base)
    crontab = _read(crontab_file) if crontab_file else None
    if crontab is not None:
        out['crontab_readable'] = True
        for line in crontab.split('\n'):
            if not line.strip() or line.strip().startswith('#'):
                continue
            out['crontab_entries'] += 1
            if any(p in line for p in patterns):
                out['matched'].append({'where': 'crontab', 'line': line.strip()})
    launchd = launchd_dir or os.path.expanduser('~/Library/LaunchAgents')
    if os.path.isdir(launchd):
        out['launchd_readable'] = True
        for fn in sorted(os.listdir(launchd)):
            if not fn.endswith('.plist'):
                continue
            out['launchd_entries'] += 1
            body = _read(os.path.join(launchd, fn)) or ''
            if any(p in body or p in fn for p in patterns):
                out['matched'].append({'where': 'launchd', 'entry': fn})
    out['total'] = out['crontab_entries'] + out['launchd_entries']
    if not out['crontab_readable'] and not out['launchd_readable']:
        out['verdict'] = 'UNKNOWN'
        out['detail'] = 'crontab 与 launchd 都读不到 ⇒ **不可判**'
        return out
    n_match = len(out['matched'])
    out['verdict'] = 'WIRED' if n_match else 'NO_SCHEDULE'
    out['detail'] = ('%d 条调度条目里 %d 条属于家庭域'
                     % (out['total'], n_match))
    return out


# ── ⑤ 知识面占比 ────────────────────────────────────────────────────

def audit_knowledge_surface(family_doc, recent_days=30):
    """`_knowledge` 占家庭域多少？近 N 天动过几个文件？

    ⚠ **只看统计**（不读任何正文）—— 家庭域内容默认只读。
    """
    out = {'domain_root': family_doc, 'exists': False,
           'knowledge_files': None, 'knowledge_bytes': None,
           'domain_files': None, 'domain_bytes': None,
           'knowledge_share_bytes': None, 'recent_files': None,
           'domain_recent_files': None,
           'top_extensions': [], 'verdict': 'UNKNOWN', 'detail': ''}
    if not os.path.isdir(family_doc):
        out['verdict'] = 'MISSING'
        out['detail'] = '家庭域目录不存在 ⇒ **不可判**'
        return out
    out['exists'] = True
    cutoff = (_now() - dt.timedelta(days=recent_days)).timestamp()
    exts = {}

    def _walk(root):
        n = 0
        b = 0
        recent = 0
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames
                           if d not in ('__pycache__', '.git')]
            for fn in filenames:
                st = _stat(os.path.join(dirpath, fn))
                if st is None:
                    continue
                n += 1
                b += st.st_size
                if st.st_mtime >= cutoff:
                    recent += 1
                ext = os.path.splitext(fn)[1].lower().lstrip('.') or '(无扩展名)'
                exts[ext] = exts.get(ext, 0) + 1
        return n, b, recent

    k_root = os.path.join(family_doc, '_knowledge')
    if os.path.isdir(k_root):
        kn, kb, kr = _walk(k_root)
        out['knowledge_files'] = kn
        out['knowledge_bytes'] = kb
        out['recent_files'] = kr
    dn, db, dr = _walk(family_doc)
    out['domain_files'] = dn
    out['domain_bytes'] = db
    out['domain_recent_files'] = dr
    if out['knowledge_bytes'] and out['domain_bytes']:
        out['knowledge_share_bytes'] = round(
            100.0 * out['knowledge_bytes'] / out['domain_bytes'], 1)
    out['top_extensions'] = sorted(exts.items(), key=lambda kv: -kv[1])[:8]
    if out['knowledge_files'] is None:
        out['verdict'] = 'NO_KNOWLEDGE'
        out['detail'] = '没有 `_knowledge/` ⇒ **不可判**'
        return out
    out['verdict'] = 'MEASURED'
    out['detail'] = ('`_knowledge` %s 个文件 / %.1f MB（占全域 %.1f%%），'
                     '近 %d 天动过 %s 个（全域 %s 个）'
                     % (out['knowledge_files'],
                        out['knowledge_bytes'] / 1048576.0,
                        out['knowledge_share_bytes'] or 0.0,
                        recent_days, out['recent_files'],
                        out['domain_recent_files']))
    return out


# ── ⑥ 设备可达性（带对照组） ─────────────────────────────────────────

def derive_control_hosts(inventory_text):
    """从权威盘点报告里**推导**对照主机（网关 / NAS）。

    ⚠ **不写死 IP** —— 只取该文档里**已登记**的私网邻居，
    且**不做全网段扫描**（守住该文档自己声明的红线）。
    """
    if not inventory_text:
        return []
    hosts = []
    for line in inventory_text.split('\n'):
        # ⚠ **只取该文档自己标记为「在线」的行**（✅ / ⚠）——
        # 表格里还有「家庭 LAN 网段」那种**范围**行（不是设备），
        # 把它们当对照组会得到一堆无意义的连接失败。
        if '✅' not in line and '⚠' not in line:
            continue
        # 明确写着「已失效 / 全端口关闭 / 未在运行」的**不是**对照组
        if any(k in line for k in ('已失效', '全端口关闭', '未在运行', '❌')):
            continue
        for m in IPV4_RE.finditer(line):
            ip = m.group(0)
            parts = ip.split('.')
            if any(p.isdigit() and int(p) > 255 for p in parts):
                continue
            if not is_private_ip(ip):
                continue
            if ip not in hosts:
                hosts.append(ip)
    return hosts


def tcp_probe(host, port, timeout=2.0):
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((host, port))
        return 'OPEN'
    except ConnectionRefusedError:
        return 'REFUSED'
    except socket.timeout:
        return 'TIMEOUT'
    except OSError as exc:
        return 'OSERROR:%s' % type(exc).__name__
    finally:
        s.close()


# ⚠ **端点必须归位测**（推广规则第十版）：本机跑着共享代理，
# `urllib` 默认会走 `http_proxy` ⇒ **测到的是代理，不是设备**。
# ⇒ 显式**绕过代理**（等价于 `curl --noproxy '*'`）——
# 这也是 `home-agent/HA_LOCAL_HANDOFF.md` 自己指定的写法。
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def http_probe(host, port, path='/', timeout=4.0):
    """**只发一次不带认证的 GET**，只取状态码，**不打印正文**。"""
    url = 'http://%s:%d%s' % (host, port, path)
    try:
        with _OPENER.open(url, timeout=timeout) as resp:
            return resp.getcode()
    except urllib.error.HTTPError as exc:
        return exc.code
    except urllib.error.URLError as exc:
        reason = getattr(exc, 'reason', None)
        return 'URLERROR:%s' % (type(reason).__name__ if reason else 'unknown')
    except Exception as exc:                       # noqa: BLE001
        return 'ERROR:%s' % type(exc).__name__


def audit_reachability(address, controls, port=8123,
                       http_probe_fn=None, tcp_probe_fn=None):
    """HA 盒子还在不在？—— **必须带对照组**。

    ⚠ `http_probe_fn` / `tcp_probe_fn` **可注入** ⇒ 判定分支
    （设备通 / 设备死 / 本机不在网段）**可以离线测**。

    ⚠ 三态严格分开：
    * `REACHABLE` —— 盒子应答
    * `DEVICE_OFFLINE` —— 盒子不通，**但对照组通** ⇒ 本机能到家庭网段
      ⇒ 这是**设备真的离线**
    * `HOST_UNREACHABLE` —— **对照组也不通** ⇒ 本机不在家庭网段
      ⇒ **「连不上」证明不了设备死**（**不可判**）
    """
    out = {'address': address, 'port': port, 'device': None,
           'controls': [], 'control_ok': False, 'verdict': 'UNKNOWN',
           'detail': ''}
    if not address:
        out['verdict'] = 'UNKNOWN'
        out['detail'] = '没有地址 ⇒ **不可判**'
        return out
    host = re.sub(r'^https?://', '', address).split(':')[0]
    http_fn = http_probe_fn or http_probe
    tcp_fn = tcp_probe_fn or tcp_probe
    out['device'] = http_fn(host, port)
    for c in controls:
        st = tcp_fn(c, 80)
        out['controls'].append({'host': c, 'tcp80': st})
        if st == 'OPEN':
            out['control_ok'] = True
    if out['device'] == 200 or (isinstance(out['device'], int)
                                 and 200 <= out['device'] < 400):
        out['verdict'] = 'REACHABLE'
        out['detail'] = '设备应答 HTTP %s' % out['device']
    elif out['control_ok']:
        out['verdict'] = 'DEVICE_OFFLINE'
        out['detail'] = ('设备不通（HTTP %s），**但对照组通** ⇒ '
                         '本机能到家庭网段 ⇒ **设备真的离线**' % out['device'])
    elif out['controls']:
        out['verdict'] = 'HOST_UNREACHABLE'
        out['detail'] = ('设备不通（HTTP %s），**对照组也不通** ⇒ '
                         '本机不在家庭网段 ⇒ **不可判**（读不到 ≠ 死）'
                         % out['device'])
    else:
        out['verdict'] = 'UNKNOWN'
        out['detail'] = '没有对照主机 ⇒ **不可判**'
    return out


# ── 组装 ────────────────────────────────────────────────────────────

def audit(root=DEFAULT_ROOT, home_agent=DEFAULT_HOME_AGENT,
          family_doc=DEFAULT_FAMILY_DOC, mode='offline',
          crontab_file=None, launchd_dir=None, inventory_rel=None,
          port=8123):
    inventory_rel = inventory_rel or DEFAULT_INVENTORY
    inventory_path = os.path.join(root, inventory_rel)
    inventory_text = _read(inventory_path)

    repo = audit_repository(home_agent)
    reports = audit_reports(home_agent)
    address = audit_address_consistency(home_agent)
    scheduling = audit_scheduling(home_agent, crontab_file, launchd_dir)
    surface = audit_knowledge_surface(family_doc)

    reach = {'verdict': 'NOT_MEASURED', 'detail': '未测（离线模式）',
             'address': None, 'port': port, 'device': None,
             'controls': [], 'control_ok': False}
    if mode in ('reachability', 'all'):
        src_addr = address.get('source_address')
        controls = derive_control_hosts(inventory_text)
        reach = audit_reachability(src_addr, controls, port=port)

    # 接线度：三条线各自通没通
    wired = {
        'version_control': repo.get('version_controlled'),
        'schedule': bool(scheduling.get('matched')),
        'device': reach.get('verdict') == 'REACHABLE',
    }
    live = sum(1 for v in wired.values() if v)
    out = {
        'generated_at': _now().isoformat(timespec='seconds'),
        'root': root,
        'mode': mode,
        'home_agent': home_agent,
        'family_doc': family_doc,
        'inventory': inventory_path,
        'repository': repo,
        'reports': reports,
        'address': address,
        'scheduling': scheduling,
        'knowledge_surface': surface,
        'reachability': reach,
        'wired': wired,
        'summary': {
            'repo_verdict': repo.get('verdict'),
            'reports_verdict': reports.get('verdict'),
            'reports_age_days': reports.get('newest_age_days'),
            'address_verdict': address.get('verdict'),
            'schedule_verdict': scheduling.get('verdict'),
            'surface_verdict': surface.get('verdict'),
            'reachability_verdict': reach.get('verdict'),
            'wired_lines': live,
            'wired_total': len(wired),
            'unwired': live == 0,
        },
    }
    return out


def render(data):
    s = data['summary']
    lines = []
    lines.append('家庭域现状（只读 · %s）—— §4.10 的第一个读数'
                 % ('离线声明对账' if data['mode'] == 'offline'
                    else '含设备实测'))
    repo = data['repository']
    lines.append('  仓库: %s' % data['home_agent'])
    lines.append('    版本控制: %s —— %s'
                 % ('**有**' if repo.get('version_controlled') else '**没有**',
                    repo.get('detail')))
    rep = data['reports']
    lines.append('    报告: **%s** —— %s'
                 % (rep.get('verdict'), rep.get('detail')))
    addr = data['address']
    lines.append('    地址一致性: **%s** —— %s'
                 % (addr.get('verdict'), addr.get('detail')))
    sch = data['scheduling']
    lines.append('    家庭域调度: **%s** —— %s'
                 % (sch.get('verdict'), sch.get('detail')))
    surf = data['knowledge_surface']
    lines.append('    知识面: **%s** —— %s'
                 % (surf.get('verdict'), surf.get('detail')))
    reach = data['reachability']
    lines.append('    设备可达性: **%s** —— %s'
                 % (reach.get('verdict'), reach.get('detail')))
    lines.append('  接线度: **%s / %s**（版本控制 / 调度 / 设备）'
                 % (s['wired_lines'], s['wired_total']))
    if s['unwired']:
        lines.append('    ⚠ **家庭域没有任何一条接线是通的**')
    lines.extend(_dvm.render_declared_section(data.get('declared_vs_measured'),
        '方案声明 vs 本机读数（§5.85）'))
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='家庭域只读探针（§4.10 第一个读数）')
    ap.add_argument('--root', default=DEFAULT_ROOT, help='work-agent 仓根')
    ap.add_argument('--home-agent', default=DEFAULT_HOME_AGENT,
                    help='home-agent 仓路径')
    ap.add_argument('--family-doc', default=DEFAULT_FAMILY_DOC,
                    help='家庭域文档根')
    ap.add_argument('--mode', default='offline',
                    choices=('offline', 'reachability', 'all'),
                    help='offline = 不发网络请求（CI 用）')
    ap.add_argument('--crontab-file', default=None,
                    help='crontab 文件路径（可注入）')
    ap.add_argument('--launchd-dir', default=None,
                    help='launchd 目录（可注入）')
    ap.add_argument('--inventory', default=None,
                    help='家庭域盘点报告（相对 --root）')
    ap.add_argument('--port', type=int, default=8123,
                    help='HA 端口（默认 8123）')
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-unwired', action='store_true',
                    help='退出码 2：家庭域一条接线都没有')
    ap.add_argument('--fail-on-declaration-drift', action='store_true',
                    help='本机专属声明漂移时退出码 3')
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：方案文档路径【可注入】** ——
    #   ⚠ **默认指向本仓的方案文档**（§5.84 的唯一真源）
    #   ⇒ ⇒ ✅ **可注入 ⇒ CI hermetic**（合成夹具不用碰真文档）
    ap.add_argument('--plan-doc', default=None,
                    help='方案文档路径（默认本仓 docs/2026-10-22-GLOBAL-ITERATION-PLAN.md）')
    args = ap.parse_args(argv)

    data = audit(root=args.root, home_agent=args.home_agent,
                 family_doc=args.family_doc, mode=args.mode,
                 crontab_file=args.crontab_file,
                 launchd_dir=args.launchd_dir,
                 inventory_rel=args.inventory, port=args.port)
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
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(render(data))
    if args.fail_on_unwired and data['summary']['unwired']:
        return 2
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            data.get('declared_vs_measured')):
        print('本机声明漂移: %s' % data['declared_vs_measured'].get('detail'),
              file=sys.stderr)
        return 3
    return 0


if __name__ == '__main__':
    sys.exit(main())
