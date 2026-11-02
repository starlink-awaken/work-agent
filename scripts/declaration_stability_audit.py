#!/usr/bin/env python3
"""**「声明腐」的稳定性体检** —— 声明腐不是一个数：追一次就稳 / 追完立刻又腐（只读 · §5.155）

⚠⚠⚥⚠⚣ **主题**（⚠ §5.154 之后的实测）——
⚠ **「声明腐」也不是一个数** —— ⚠ 它分成两种**处置完全不同**的东西：
| 形态 | 特征 | 处置 |
|---|---|---|
| **追一次就稳** | 实测值**稳定** ⇒ 改声明一次即长期对上 | ✅ **订正文档**（⚠ §5.155 实证：改声明 ⇒ 该面由红转绿） |
| **追完立刻又腐** | 实测值**自己在长** ⇒ 改完声明还会腐 | ⚠ **不是订正文档能解决的** ⇒ ⇒ 它问的是【**这个指标该不该进声明面**】 |

⚠⚠⚥⚠⚣ **为什么必须用【两次读】才能分**（⚠ §5.155 实测）——
⚠ ⚠ **一次读**只能看见「声明 ≠ 实测」⇒ ⇒ **看不出这个差是【一次性的漂移】还是【一直在动】**
⚠ ⚠ ⇒ ⇒ **两次读之间实测值变了没变** ⇒ ⇒ **这是唯一能把两类分开的口径**
⚠ ⚠ ⇒ ⇒ ⚠ **而且这是【只读】的**（⚠ 两次读是两个已存在的观测产物 ⇒ ⇒ 不许再跑一次探针）

⚠⚠⚥⚠⚣ **实测到的订正**（⚠ §5.155 · `measured_from 2026-10-31`）——
⚠ ⚠ `home.wired_lines`（⚠ mini）⇒ 声明 **0** · 实测 **1** ⇒ **MISMATCH**
⚠ ⚠ ⇒ ⇒ 追一次就稳（⚠ `home-agent` **已在 git 仓** · 首提交 `a9e0f5d` ⇒ **这个差是【一次性的】**）
⚠ ⚠ ⇒ ⇒ ✅ **改声明 ⇒ 该面由红转绿**（⚠ **实测**：`exit 3` ⇒ `exit 0`）
⚠ ⚠ ⚠ `card_records.history_rows` 等 ⇒ 声明 392 · 实测 398 ⇒ **MISMATCH**
⚠ ⚠ ⇒ ⇒ ⚠⚠⚥ **两次读之间完全相同**（⚠ 12 分钟内 398 / 392 / 6 / 398 **一字不差**）
⚠ ⚠ ⇒ ⇒ ⇒ ⇒ ⚠ **所以它其实也是「追一次就稳」** ⇒ ⇒ **我上一波（§5.154）把它说成
⚠⚠⚥⚠⚣ 「追完立刻又腐」是【没有证据的】⇒ ⇒ ⇒ 本波订正那条结论**（⚠ §5.155 已登记）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试

用法：
    python3 scripts/declaration_stability_audit.py --earlier a.json --later b.json
    python3 scripts/declaration_stability_audit.py --earlier a.json --later b.json --json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402 —— 读数的出处唯一真源
# ⚠⚠⚥⚠⚣ **§5.157：状态名引它，不复制**（⚠ 「缩水了」那个状态）
from _declared_vs_measured import REGRESSED_STATE  # noqa: E402

#: ⚠⚠⚥ **探针声明面里「声明与实测不一致」那个状态名**（⚠ 口径写死在这儿）
MISMATCH_STATE = 'MISMATCH'
#: ⚠⚠⚥ **两种形态**（⚠ **不许折成一个数**）
STABLE_DRIFT = 'STABLE_DRIFT'
MOVING_DRIFT = 'MOVING_DRIFT'
#: ⚠⚠⚥⚠⚣ **「读不到」那个状态名**（⚠ 读不到 ≠ 0 ≠ 空 ⇒ ⇒ 必须单列）
UNREADABLE_STATE = 'UNREADABLE'
#: ⚠⚠⚥⚠⚣ **「归别的探针管」那个状态名**（⚠ 那是【不是本探针的】⇒ ⇒ 不是声明腐）
UNKNOWN_STATE = 'UNKNOWN_METRIC'
#: ⚠⚠⚥⚠⚣ **§5.157：「下限声明被跌破」那个形态名**（⚠ **那不是声明腐** ⇒ ⇒ **那是真出事**）
REGRESSED_KIND = 'REGRESSED'


def _load_json(path):
    """⚠ **读一份 JSON** ⇒ ⇒ **读不到 ⇒ `(None, 原因)`**（⚠ 不许折成「空」）。"""
    try:
        with open(path, 'r', encoding='utf-8') as fh:
            return json.load(fh), None
    except (OSError, ValueError) as exc:
        return None, '%s: %s' % (type(exc).__name__, exc)


def collect_mismatches(payload):
    """⚠ **从一份探针产物里取「声明 ≠ 实测」的条目** ⇒ ⇒ **纯函数**。

    ⚠⚠⚥⚠⚣ **只认 `MISMATCH`**（⚠ `UNKNOWN_METRIC` 是「归别的探针管」⇒ ⇒ **不是声明腐**）
    ⚠⚠⚥⚠⚣ **`UNREADABLE` 也单列**（⚠ 读不到 ≠ 0 ⇒ ⇒ 不许折进「声明腐」）

    ⚠⚠⚥⚠⚣ **§5.157：下限声明被跌破 ⇒ 【不是声明腐】** ⇒ ⇒ **单列一个桶**
    ⇒ ⇒ **「实物缩水」是事故，不是「文档没跟上」** ⇒ ⇒ **两者不许折在一起**

    :returns: ``{'mismatches': {path: measured}, 'unreadable': [...],
                  'regressed': {path: measured}, 'node': str}``
    """
    out = {'mismatches': {}, 'unreadable': [], 'regressed': {}, 'node': None}
    if not isinstance(payload, dict):
        return out
    dvm = payload.get('declared_vs_measured')
    if not isinstance(dvm, dict):
        return out
    out['node'] = dvm.get('machine_node')
    for chk in dvm.get('checks') or []:
        if not isinstance(chk, dict):
            continue
        state = chk.get('state')
        path = chk.get('path')
        if not path:
            continue
        if state == MISMATCH_STATE:
            out['mismatches'][path] = chk.get('measured')
        elif state == UNREADABLE_STATE:
            out['unreadable'].append(path)
        elif state == REGRESSED_STATE:
            out['regressed'][path] = chk.get('measured')
    return out


def classify(earlier, later):
    """⚠⚠⚥⚠⚣ **把两次读之间的差异分成两类** ⇒ ⇒ **纯函数**。

    ⚠⚠⚥ **口径**（⚠ 只有一条）：
      · ⚠ **两次读里都是「声明 ≠ 实测」** ⇒ ⇒ **它是声明腐**
      · ⚠ **两次读的实测值相同** ⇒ ⇒ **【追一次就稳】**（⚠ 差是【一次性的】）
      · ⚠ **两次读的实测值不同** ⇒ ⇒ **【追完立刻又腐】**（⚠ 实测自己在动）
      · ⚠ **只有一次读是 MISMATCH** ⇒ ⇒ **【追完就稳】**（⚠ 它自己追上来了）

    ⚠⚠⚥⚠⚣ **⚠ 只在一台机上比较**（⚠ 两次读必须是**同一台机**⇒ ⇒ 否则那是两台机的差）

    :returns: ``{'items': [...], 'counts': {...}}``
    """
    e = collect_mismatches(earlier)
    l = collect_mismatches(later)
    out = {'items': [], 'counts': {STABLE_DRIFT: 0, MOVING_DRIFT: 0},
           'same_machine': bool(e['node'] and l['node'] and e['node'] == l['node']),
           'nodes': [e['node'], l['node']],
           # ⚠⚠⚥⚠⚣ **§5.157：缩水单列**（⚠ 它不进「声明腐」的两类）
           'regressed': dict(e['regressed']),
           'regressed_count': len(e['regressed'])}
    if not out['same_machine']:
        # ⚠⚠⚥⚠⚣ **两台机的读数不许互相比**（⚠ 那不是「在动」⇒ ⇒ 是「配置是机器相对的」）
        # ⚠⚠⚥⚠⚣⚠⚣ **⚠ 而「读不到节点」不许说成「不是同一台机」**（⚠ 那是【不知道】⇒ ⇒ 不是【知道不同】）
        if not (e['node'] and l['node']):
            out['detail'] = ('⚠ **读不到机器节点**（%s vs %s）⇒ ⇒ **不可比**'
                             '（⚠ 读不到 ≠ 不同机 ⇒ ⇒ 不许说「不是同一台机」）'
                             % (e['node'], l['node']))
        else:
            out['detail'] = ('⚠ **两次读不是同一台机**（%s vs %s）⇒ ⇒ **不许比**'
                             '（⚠ 那不是「在动」⇒ ⇒ 是「两台机的配置本来就不同」）'
                             % (e['node'], l['node']))
        return out
    all_paths = sorted(set(e['mismatches']) | set(l['mismatches']))
    for path in all_paths:
        in_e = path in e['mismatches']
        in_l = path in l['mismatches']
        if in_e and in_l:
            mv_e = e['mismatches'][path]
            mv_l = l['mismatches'][path]
            kind = STABLE_DRIFT if mv_e == mv_l else MOVING_DRIFT
            note = ('两次读的实测值相同（%s）⇒ ⇒ **追一次就稳**' % mv_e
                    if kind == STABLE_DRIFT
                    else '两次读的实测值不同（%s ⇒ %s）⇒ ⇒ **追完立刻又腐**' % (mv_e, mv_l))
        elif in_e:
            kind = STABLE_DRIFT
            note = '只有第一次读是「声明 ≠ 实测」⇒ ⇒ **它自己追上来了**（追完就稳）'
        else:
            kind = STABLE_DRIFT
            note = '只有第二次读是「声明 ≠ 实测」⇒ ⇒ **它刚变**（追一次就稳）'
        out['items'].append({'path': path, 'kind': kind, 'note': note,
                             'earlier_measured': e['mismatches'].get(path),
                             'later_measured': l['mismatches'].get(path)})
        out['counts'][kind] = out['counts'].get(kind, 0) + 1
    return out


def render(res):
    """⚠ **人看的版本**（⚠ 逐条点名 ⇒ ⇒ 不许只给一个数）。"""
    lines = []
    if not res.get('same_machine'):
        lines.append('⚠ %s' % (res.get('detail') or '**不可比**'))
        return '\n'.join(lines)
    counts = res.get('counts') or {}
    lines.append('声明腐稳定性体检（只读 · §5.155）')
    lines.append('  追一次就稳: **%d** · 追完立刻又腐: **%d**'
                 % (counts.get(STABLE_DRIFT, 0), counts.get(MOVING_DRIFT, 0)))
    reg = res.get('regressed') or {}
    if reg:
        lines.append('  ⚠ **下限声明被跌破: %d 条**（⚠ **那不是声明腐 ⇒ ⇒ 是真出事**）'
                     % len(reg))
        for path, measured in sorted(reg.items()):
            lines.append('    · `%s` ⇒ **跌破下限**（实测 **%s**）' % (path, measured))
    for it in res.get('items') or []:
        lines.append('    · `%s` ⇒ **%s** —— %s'
                     % (it['path'], it['kind'], it['note']))
    if not (res.get('items') or []):
        lines.append('    · ⚠ **两次读之间没有「声明 ≠ 实测」的条目**'
                     '（⚠ 不许折成「全好」⇒ ⚠ 那是「这次没看见」）')
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='声明腐稳定性体检（只读 · §5.155）')
    ap.add_argument('--earlier', required=True, help='早一次读的探针产物（JSON）')
    ap.add_argument('--later', required=True, help='晚一次读的探针产物（JSON）')
    ap.add_argument('--json', action='store_true', help='只出 JSON')
    args = ap.parse_args(argv)

    earlier, err_e = _load_json(args.earlier)
    later, err_l = _load_json(args.later)
    if err_e or err_l:
        msg = '⚠ **读不到观测产物**（%s）' % (err_e or err_l)
        if args.json:
            print(json.dumps({'verdict': 'UNREADABLE', 'detail': msg},
                             ensure_ascii=False, indent=2))
        else:
            print(msg)
        return 1
    res = classify(earlier, later)
    res['verdict'] = 'READ'
    prov = provenance()
    prov['tool'] = 'declaration_stability_audit'
    prov['mode'] = 'offline'
    prov['observations'] = [args.earlier, args.later]
    res['provenance'] = prov
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(res))
    return 0


if __name__ == '__main__':
    sys.exit(main())
