#!/usr/bin/env python3
"""kems 蒸馏链只读探针：把 W1 ② 的现状变成实测读数。

全局方案 v2 的 W1 第 ② 步写的是：

    ② 蒸馏（v2 新增：**这一步现在是空的**，必须先跑通）
       kems-intake.py（补 frontmatter）→ kems-real-distill.py / kems-fusion.py
       → _knowledge/<50-concepts|30-execution|10-systems>/*.md

2026-10-22 实测发现三处与方案不符：

  1. **不是「空的」** —— 蒸馏链跑通过：12 个域都有 `instances.yaml`，
     另有 88 份 evidence。真实产物是 `~/.kems-pilot/domains/<域>/instances.yaml`
     与 `~/.kems-pilot/evidence/*.json`。
  2. **`_knowledge/<50-concepts|30-execution|10-systems>/` 是幻觉** —— 这三个目录
     在仓库与运行时**都从未存在过**。
  3. **① 与 ② 之间少了一步** —— 蒸馏的输入是域内**控制面**
     （`_control/TIMELINE.md` 等），不是策展选出的原始 docx：
     `原始资料 →（人工整理）→ 控制面 → 蒸馏 → instances.yaml`。
     那一环是主环里**唯一需要人动手**的部分，方案没写它。

**「停更」不是「从来没有」** —— 所以本探针把三件事分开报：
每个域有多少真实实例、管道状态快照有多旧、域的控制面有多旧。

**只读**：不写任何文件、不跑任何 kems 脚本（它们会写 `~/.kems-pilot/`）、
不读文件内容（只看路径与行首结构）。

用法：
    python3 scripts/kems_pipeline_probe.py
    python3 scripts/kems_pipeline_probe.py --json
    python3 scripts/kems_pipeline_probe.py --fail-on-stale        # 管道状态快照过期

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-stale` 且管道状态快照过期；
3 = `--fail-on-gate-alert` 且有域门禁告警；
4 = `--fail-on-stale-control` 且有域控制面停更超阈值。
5 = `--fail-on-declaration-drift` 且本机专属的方案声明与读数不一致。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memory_layer_probe as mlp  # noqa: E402  —— 复用域注册表解析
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

# ⚠⚠⚥⚠⚥⚠⚥ **§5.85：本探针的声明白名单** ——
#   ⚠ **只有下面这张表里的路径可被核对**（⚠ **不许让文档指定任意 JSON 路径**）
DECLARED_METRICS = {
    # ⚠⚠⚥ **§7「知识加工率」那行的【机器侧】** ——
    #   ⚠⚠⚥ **注意：那一行的「加工率」本身来自散文（本方案开篇勘查）**
    #   ⇒ ⇒ ⚠ **机检只能核「机器侧那半」** ⇒ ⇒ **散文那半必须明说不可机检**
    'kems.domains_with_instances': ('summary', 'domains_with_instances'),
    'kems.instances_total': ('summary', 'instances_total'),
    'kems.evidence_count': ('evidence', 'count'),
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
         'evidence': data.get('evidence') or {}},
        plan_path=plan_path, whitelist=DECLARED_METRICS)


DEFAULT_KEMS_ROOT = os.path.expanduser('~/.kems-pilot')
DEFAULT_ROOT = os.path.expanduser('~/Documents')
DEFAULT_REGISTRY = os.path.join(DEFAULT_ROOT, '@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')
PIPELINE_STATUS = os.path.join('domains', 'domains-pipeline-status.json')
DEFAULT_STALE_DAYS = 14

# instances.yaml 的极简行解析（**不依赖 PyYAML** —— 换机器就没了，
# 依赖它的闸门在 CI 上永远不可能阻断；见本仓既有教训）
_TYPE_RE = re.compile(r'^(\s*)([A-Za-z][A-Za-z0-9_]*):\s*(.*)$')
_ITEM_RE = re.compile(r'^(\s*)-\s+(\w+):')
_SOURCE_RE = re.compile(r'^\s+source:\s*(.+?)\s*$')

# 管道状态 JSON 里的 verdict 存的是**上游脚本捕获的原始 stdout 行**，
# 形如 '"verdict": "PASS",' —— 必须归一化，否则 `== 'ALERT'` 恒不成立，
# 门禁告警会被静默吞成空列表（这正是本仓反复要治的「静默零」）。
_VERDICT_RE = re.compile(r'"verdict"\s*:\s*"([A-Za-z_]+)"')


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _fmt_ts(ts):
    if not ts:
        return None
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat(timespec='seconds')


def normalize_verdict(raw):
    """把管道状态里的 verdict 归一化成裸词（PASS / FAIL / OK / ALERT / REJECT）。

    兼容三种来源：
      * 裸词            `PASS`
      * 上游捕获的 stdout  `"verdict": "PASS",`
      * 嵌套 dict        `{"verdict": "PASS"}`
    """
    if isinstance(raw, dict):
        raw = raw.get('verdict')
    if not isinstance(raw, str):
        return None
    m = _VERDICT_RE.search(raw)
    if m:
        return m.group(1)
    token = raw.strip().strip('"').strip(',').strip()
    return token or None


def parse_instances(text):
    """从 instances.yaml 里数出各类别条数与来源文件集合。

    结构: `instances:` 下是二级键（类别名），其下是 `- id: ...` 列表项，
    每个列表项下面是更深的属性（date / title / source ...）。

    只读行首结构，不做通用 YAML 解析。层级靠**缩进**判定：

      * 类别键 = `instances:` 之后第一个缩进键，缩进为 ``category_indent``
      * 条目   = 列表标记行（`- key:`），缩进为 ``item_indent``
      * 属性   = 更深的键 —— **不得**被当成类别，否则每条只会数中第一条
        （条目里的 `date:` 缩进更深，一旦被误判成类别，后续条目就全被丢弃）

    这条坑是实测踩出来的：改坏那版让总数从 133 塌成 16。
    """
    counts = {}
    sources = set()
    in_instances = False
    current = None
    category_indent = None
    item_indent = None
    for raw in text.split('\n'):
        if not raw.strip() or raw.lstrip().startswith('#'):
            continue
        if not in_instances:
            if raw.rstrip() == 'instances:':
                in_instances = True
            continue
        if raw[:1] not in (' ', '\t'):
            break
        stripped = raw.lstrip()
        indent = len(raw) - len(stripped)
        is_item = bool(_ITEM_RE.match(raw))
        if is_item and item_indent is None:
            item_indent = indent
        if not is_item and category_indent is None:
            category_indent = indent
        if is_item:
            if item_indent is not None and indent == item_indent and current:
                counts[current] = counts.get(current, 0) + 1
            continue
        if category_indent is not None and indent == category_indent:
            m = _TYPE_RE.match(raw)
            if m:
                current = m.group(2)
                counts.setdefault(current, 0)
            continue
        m = _SOURCE_RE.match(raw)
        if m and current:
            val = m.group(1).strip().strip('"\'')
            if val:
                sources.add(val)
    return counts, sorted(sources)


def _read_text(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


def _read_json(path):
    try:
        with open(path, encoding='utf-8') as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _age_days(epoch):
    if not epoch:
        return None
    return (_now() - dt.datetime.fromtimestamp(epoch, dt.timezone.utc)).days


def _control_freshness(domain_dir):
    """域内控制面（蒸馏的真正输入）的最新文件时间。"""
    ctl = os.path.join(domain_dir, '_control')
    if not os.path.isdir(ctl):
        return {'control_dir': ctl, 'exists': False, 'newest_mtime': None,
                'newest_epoch': None, 'newest_file': None, 'age_days': None}
    newest, newest_file = 0, None
    for dp, _dirs, files in os.walk(ctl):
        for f in files:
            p = os.path.join(dp, f)
            try:
                mt = os.path.getmtime(p)
            except OSError:
                continue
            if mt > newest:
                newest, newest_file = mt, p
    return {'control_dir': ctl, 'exists': True, 'newest_mtime': _fmt_ts(newest),
            'newest_epoch': newest or None, 'newest_file': newest_file,
            'age_days': _age_days(newest) if newest else None}


def _evidence_freshness(kems_root):
    """evidence 目录的读数 —— ⚠ **只数 evidence 产物**（§5.108 的实测）。

    ⚠⚠⚥⚠⚣ **为什么「不是 .json 的文件」不许算进去**（**一处假红**，实测于
    mini · 2026-10-26）：⚠ **`evidence/` 里躺着一个 `kems-s8-coldstart.py`**
    ⇒ ⚠ **它是「冷启动验收协议样例」脚本，不是 evidence 产物**
    ⇒ ⇒ ⚠ **探针把它算进去 ⇒ 读数 89，而真正的 evidence 只有 88 份**
    ⇒ ⇒ ⚠ **差 1 ⇒ 假红** ⇒ ⇒ ⚠⚠⚥ **差点把一条【本来就对】的声明刷成假读数**
    ⇒ ⇒ ✅ **而这个口径是探针【自己写下的】**（本文件的 docstring：
    「真实产物是 … `~/.kems-pilot/evidence/*.json`」）⇒ ⇒ **实现跑偏了，不是口径变了**
    ⇒ ⇒ ⚠⚠ **但它不许被悄悄吞掉** ⇒ ⇒ ✅ **单列一个桶**（看得见 ⇒ 可清理）。

    ⚠⚠⚥ **「差 1」为什么最危险**（推广规则第二百七十二版）：
    ⚠ **假红差 1 时，人最容易说「就差一个，算了，刷上去吧」**
    ⇒ ⇒ ⚠ **而「按机器刷声明」是带偏移的写操作** ⇒ ⇒ **刷上去就成了新基线**
    ⇒ ⇒ ⚠⚠⚥ **⇒ 先查清「差的那一个是什么」，再决定改哪边**。
    """
    ev = os.path.join(kems_root, 'evidence')
    try:
        names = os.listdir(ev)
    except OSError:
        return {'dir': ev, 'exists': False, 'count': 0, 'dirs': 0,
                'newest_mtime': None, 'non_artifacts': []}
    files, dirs, newest = 0, 0, 0
    non_artifacts = []
    for n in names:
        p = os.path.join(ev, n)
        if os.path.isdir(p):
            dirs += 1
            continue
        if not n.endswith('.json'):
            non_artifacts.append(n)
            continue
        files += 1
        try:
            mt = os.path.getmtime(p)
        except OSError:
            continue
        newest = max(newest, mt)
    return {'dir': ev, 'exists': True, 'count': files, 'dirs': dirs,
            'newest_mtime': _fmt_ts(newest),
            'non_artifacts': sorted(non_artifacts)}


def _collect_raw(kems_root, registry, stale_days):
    """**采集本体**（不含判定）—— 判定由 `compute_verdict` 统一算（§5.63）。"""
    kems_root = os.path.abspath(os.path.expanduser(kems_root))
    status_path = os.path.join(kems_root, PIPELINE_STATUS)
    status = _read_json(status_path)
    pipeline = {}
    asof = None
    if isinstance(status, dict):
        asof = status.get('asof')
        for entry in status.get('domains', []) or []:
            if isinstance(entry, dict) and entry.get('domain'):
                pipeline[entry['domain']] = {
                    k: normalize_verdict(v)
                    for k, v in entry.items() if isinstance(v, dict)
                }

    reg_text = _read_text(registry) or ''
    domains = []
    for entry in mlp.parse_domain_registry(reg_text):
        domain_dir = mlp.resolve_domain_dir(registry, entry.get('path'))
        data_class = mlp.classify_domain(entry.get('id'), entry.get('path'))
        row = {
            'id': entry.get('id'),
            'dir': domain_dir,
            'data_class': data_class,
            'instance_counts': {},
            'instances_total': 0,
            'source_files': 0,
            'source_file_names': [],
            'instances_path': None,
            'instances_present': False,
            'pipeline': pipeline.get(entry.get('id'), {}),
            'control': {'exists': False, 'newest_mtime': None, 'age_days': None},
        }
        if domain_dir:
            inst = os.path.join(kems_root, 'domains', entry.get('id') or '', 'instances.yaml')
            row['instances_path'] = inst
            text = _read_text(inst)
            if text is not None:
                counts, sources = parse_instances(text)
                row['instances_present'] = True
                row['instance_counts'] = counts
                row['instances_total'] = sum(counts.values())
                row['source_files'] = len(sources)
                row['source_file_names'] = sources
            row['control'] = _control_freshness(domain_dir)
        domains.append(row)

    evidence = _evidence_freshness(kems_root)

    status_age_days = None
    if asof:
        try:
            asof_date = dt.date.fromisoformat(str(asof))
            status_age_days = (dt.date.today() - asof_date).days
        except ValueError:
            pass

    gate_alerts = [d['id'] for d in domains
                   if (d.get('pipeline') or {}).get('gate') == 'ALERT']
    stale_control = [d['id'] for d in domains
                     if (d.get('control') or {}).get('age_days') is not None
                     and (d.get('control') or {})['age_days'] > stale_days]
    distill_inputs = {}
    for d in domains:
        for name in d.get('source_file_names') or []:
            distill_inputs[name] = distill_inputs.get(name, 0) + 1

    by_class = {}
    for d in domains:
        by_class.setdefault(d['data_class'], 0)
        by_class[d['data_class']] += d['instances_total']

    newest_control = 0.0
    for d in domains:
        ep = (d.get('control') or {}).get('newest_epoch')
        if ep:
            newest_control = max(newest_control, ep)

    return {
        'generated_at': _now().isoformat(timespec='seconds'),
        'kems_root': kems_root,
        'registry': registry,
        'pipeline_status_path': status_path,
        'pipeline_status_present': bool(status),
        'pipeline_asof': asof,
        'pipeline_status_age_days': status_age_days,
        'pipeline_status_stale': (status_age_days is not None
                                  and status_age_days > stale_days),
        'stale_threshold_days': stale_days,
        'evidence': evidence,
        'domains': domains,
        'distill_inputs': dict(sorted(distill_inputs.items(),
                                      key=lambda kv: (-kv[1], kv[0]))),
        'summary': {
            'domains_with_instances': sum(1 for d in domains if d['instances_present']),
            'instances_total': sum(d['instances_total'] for d in domains),
            'instances_by_data_class': by_class,
            'instances_in_include_set': sum(
                d['instances_total'] for d in domains
                if d['data_class'] in ('public', 'internal')),
            'gate_alert_domains': sorted(gate_alerts),
            'stale_control_domains': sorted(stale_control),
            'newest_control_mtime': _fmt_ts(newest_control) if newest_control else None,
        },
    }


def compute_verdict(data):
    """**读数必须自带判定**（§5.63）。

    ⚠⚠⚠ **只报不改判**：退出码仍由 `--fail-on-*` 决定 ⇒ 本函数**不改变任何退出码**。
    ⚠⚠ **「读不到」不许被当成「没异常」**（§5.6：「停更」≠「从来没有」）：
    管道状态快照**不存在** ⇒ `pipeline_status_stale` 本来就是 `False`
    （`status_age_days` 是 `None`）⇒ **光看 stale 会把它当成「没问题」**。
    ⇒ ⇒ 这里**显式补一条 `NO_STATUS`**（读不到 ＝ 不可判）。
    ⚠ **优先级 = 「发现」先于「不可判」** ⇒ 有真问题时先报真问题，
    但**条件全列出来**，不让任何一个被藏起来。
    """
    summary = data.get('summary') or {}
    conditions = []
    if data.get('pipeline_status_stale'):
        conditions.append('STALE_PIPELINE')
    if summary.get('gate_alert_domains'):
        conditions.append('GATE_ALERT')
    if summary.get('stale_control_domains'):
        conditions.append('STALE_CONTROL')
    if not data.get('pipeline_status_present'):
        conditions.append('NO_STATUS')
    verdict = conditions[0] if conditions else 'OK'
    detail = ('、'.join(conditions) if conditions else '无异常条件')
    return verdict, conditions, detail


def collect(kems_root, registry, stale_days):
    """采集 + **自带判定**（§5.63）—— 读数里必须看得出「这轮过没过」。"""
    data = _collect_raw(kems_root, registry, stale_days)
    verdict, conditions, detail = compute_verdict(data)
    data['verdict'] = verdict
    data['verdict_conditions'] = conditions
    data['verdict_detail'] = detail
    return data


def render(data):
    s = data['summary']
    lines = []
    lines.append('kems 蒸馏链现状（只读 · 实测）')
    lines.append(f"  kems 根 {data['kems_root']}")
    asof = data.get('pipeline_asof')
    age = data.get('pipeline_status_age_days')
    if asof:
        stale = '  ⚠ 过期' if data.get('pipeline_status_stale') else ''
        lines.append(f"  管道状态快照 asof={asof}（{age} 天前{stale}）")
    else:
        lines.append('  管道状态快照：缺失')
    ev = data['evidence']
    lines.append(f"  evidence: {ev['count']} 份，最后修改 {ev.get('newest_mtime')}")
    if ev.get('non_artifacts'):
        lines.append("    ⚠ **目录里躺着不是 evidence 产物的文件**（**%d** 个）"
                     " ⇒ ⇒ **它们不算进读数，但它们得被看见**：%s"
                     % (len(ev['non_artifacts']),
                        '、'.join(ev['non_artifacts'][:5])))
    cls = s.get('instances_by_data_class') or {}
    cls_txt = ' · '.join(f"{k} {v}" for k, v in sorted(cls.items()))
    lines.append(f"  实例合计 {s['instances_total']}（{cls_txt}），"
                 f"纳入集 {s['instances_in_include_set']}，有实例的域 {s['domains_with_instances']}")
    di = data.get('distill_inputs') or {}
    if di:
        top = ', '.join(f"{k}×{v}" for k, v in list(di.items())[:6])
        lines.append(f"  蒸馏输入（控制面）: {top}")
    lines.append(f"{'域':<15}{'class':<16}{'实例':>5}{'来源':>5}  "
                 f"{'intake':<7}{'fusion':<7}{'artifact':<9}{'gate':<7}{'控制面最新':<12}天")
    for d in data['domains']:
        p = d.get('pipeline') or {}
        ctl = d.get('control') or {}
        lines.append(
            f"{d['id']:<15}{str(d['data_class']):<16}{d['instances_total']:>5}"
            f"{d['source_files']:>5}  {str(p.get('intake')):<7}{str(p.get('fusion')):<7}"
            f"{str(p.get('artifact')):<9}{str(p.get('gate')):<7}"
            f"{str(ctl.get('newest_mtime') or '-')[:10]:<12}{ctl.get('age_days')}")
    if s['gate_alert_domains']:
        lines.append(f"  ⚠ gate 告警域（真实逾期或门禁失守）: "
                     f"{', '.join(s['gate_alert_domains'])}")
    if s['stale_control_domains']:
        lines.append(f"  ⚠ 控制面停更超 {data['stale_threshold_days']} 天的域: "
                     f"{len(s['stale_control_domains'])} 个")
    lines.append('  注意: 「停更」不是「从来没有」—— 有实例 ≠ 现在在跑')
    lines.append('  注意: 蒸馏的输入是控制面（_control/*），不是策展选出的原始资料'
                 ' —— ① 与 ② 之间缺「人工整理」这一步')
    lines.extend(_dvm.render_declared_section(data.get('declared_vs_measured'),
        '方案声明 vs 本机读数（§5.85）'))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='kems 蒸馏链只读探针')
    ap.add_argument('--kems-root', default=DEFAULT_KEMS_ROOT)
    ap.add_argument('--root', default=DEFAULT_ROOT)
    ap.add_argument('--registry', default=None)
    ap.add_argument('--max-stale-days', type=int, default=DEFAULT_STALE_DAYS)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-stale', action='store_true')
    ap.add_argument('--fail-on-gate-alert', action='store_true')
    ap.add_argument('--fail-on-stale-control', action='store_true')
    ap.add_argument('--fail-on-declaration-drift', action='store_true',
                    help='本机专属声明漂移时退出码 5')
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：方案文档路径【可注入】** ——
    #   ⚠ **默认指向本仓的方案文档**（§5.84 的唯一真源）
    #   ⇒ ⇒ ✅ **可注入 ⇒ CI hermetic**（合成夹具不用碰真文档）
    ap.add_argument('--plan-doc', default=None,
                    help='方案文档路径（默认本仓 docs/2026-10-22-GLOBAL-ITERATION-PLAN.md）')
    args = ap.parse_args(argv)

    root = os.path.abspath(os.path.expanduser(args.root))
    registry = os.path.abspath(os.path.expanduser(args.registry)) if args.registry else \
        os.path.join(root, '@公共', '_control', 'L4-DOMAIN-REGISTRY.yaml')
    kems_root = os.path.abspath(os.path.expanduser(args.kems_root))
    if not os.path.isdir(kems_root):
        print(f"kems 根目录不存在: {kems_root}", file=sys.stderr)
        return 1

    data = collect(kems_root, registry, args.max_stale_days)
    # ⚠⚠⚠ **读数必须自带出处**（§5.62）：测量时刻 + 机器身份。
    #   （判定 `verdict` 已由 `collect()` 一并带上 —— §5.63）
    plan_doc = os.path.abspath(os.path.expanduser(
        args.plan_doc or _dvm.default_plan_path()))
    data['provenance'] = provenance()
    # ⚠⚠⚥⚠⚥⚠⚥ **§5.85：第 14 面（「方案声明 vs 本机读数」）接上本探针** ——
    #   ⚠ **比较逻辑在共享实现里**（`scripts/_declared_vs_measured.py`）
    #   ⇒ ⇒ ⚠ **本探针只提供两样东西**：① **自己的白名单** ② **自己的读数段**
    #   ⇒ ⇒ ⚠ **不读别的探针的输出** ⇒ ⇒ **没有读数总线**（§4.9 守住）
    #   ⚠⚠⚥⚠⚥ **判定只进报告层，不进退出码** —— ⚠ **CI 上的读数必然与本机不同**
    #   ⇒ ⇒ ⚠ **拿它当门禁就是恒红**（§7 表头明写）
    data['declared_vs_measured'] = declared_section(data, plan_doc)

    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))

    if args.fail_on_stale and data.get('pipeline_status_stale'):
        print(f"管道状态快照已过期: asof={data.get('pipeline_asof')} "
              f"({data.get('pipeline_status_age_days')} 天前)", file=sys.stderr)
        return 2
    if args.fail_on_gate_alert and data['summary']['gate_alert_domains']:
        print(f"gate 告警域: {', '.join(data['summary']['gate_alert_domains'])}",
              file=sys.stderr)
        return 3
    if args.fail_on_stale_control and data['summary']['stale_control_domains']:
        print(f"控制面停更域: {', '.join(data['summary']['stale_control_domains'])}",
              file=sys.stderr)
        return 4
    if args.fail_on_declaration_drift and _dvm.has_local_declaration_drift(
            data.get('declared_vs_measured')):
        print('本机声明漂移: %s' % data['declared_vs_measured'].get('detail'),
              file=sys.stderr)
        return 5
    return 0


if __name__ == '__main__':
    sys.exit(main())
