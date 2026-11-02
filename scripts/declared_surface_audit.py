#!/usr/bin/env python3
"""**「声明面」体检** —— 「方案是不是腐了」这件事【没有单一裁决】（只读 · §5.152）

⚠⚠⚥⚠▣ **主题**（⚠ §5.152 的实测）——
⚠ ① **真腐被看见了，然后被「合法化」了**：
⚠ ⚠ `bot_pool.bots_declared` 的声明写着 **4**，⚠ 而派工表里已经是 **7**
⚠ ⇒ ⇒ `bot_dispatch_probe::--fail-on-declaration-drift` 在 **2026-10-29** 就跑出
⚠ ⚠ **exit 10（红）** ⇒ ⇒ ⚠ 而它被收进了 `docs/GATE-BASELINE.json` 的 **`accepted_red`**
⚠ ⇒ ⇒ ⇒ **「在册红」不是「已知红」，是【没人修】**（⚠ §5.60：⚠ 读不到 ≠ 0 ≠ 不在）
⚠ ② **而它【结构上】不能在 CI 上守**：
⚠ ⚠ **声明是逐机器的**（⚠ 〔机检 `x.y=N` @Mac-mini〕）⇒ ⇒ **CI 上没有「本机」**
⚠ ⇒ ⇒ ⇒ 探针自己的声明面在 CI 上**恒「不可判」** ⇒ ⇒ **把它接进 CI 只会是假绿**
⚠ ⇒ ⇒ ⇒ **所以要有一层【机器无关】的声明核算** ⇒ ⇒ ⇒ **这就是本文件**

⚠⚠▣ **四个面**（⚠ 各报各的 ⇒ ⇒ 不许折成一个数）——
| 面 | 问的是 | 能不能在 CI 上判 |
|---|---|---|
| **① 结构面** | 声明有几条 · 谁认领 · 有没有一条被两个探针认领 | ✅ 能 |
| **② 归属面** | **每条声明的主人是谁** | ✅ 能 |
| **③ CI 可算面** | ⚠ **仓内就能算的声明** ⇒ ⇒ **机器无关**地对账 | ✅ 能 |
| **④ 在册红总账** | ⚠ `accepted_red` 里登记了多少红 · 属于哪一类 | ✅ 能（⚠ 快照必腐） |

⚠⚠▥⚠▣ **⚠ 面 ③ 是本波的真交付** ——
⚠ **登记的是【谁算】，不是【算式】** ⇒ ⇒ **算式永远只有一份**（⚠ 在探针里）
⚠ ⇒ ⇒ **唯一实现不许复制**（§5.85「一份事实分成两路」的病）
⚠ ⚠⚠⚥ **登记条件（三条都要满足）** ——
⚠ ① **纯仓内可算**（⚠ 不碰真机 / 不碰网络）⇒ ⇒ CI 上跑得出同一个数
⚠ ② **两机同值**（⚠ 声明是逐机器的 ⇒ ⇒ 若两机可能不同 ⇒ 不许登记）
⚠ ③ **登记项的入口必须【读不到就报错误】**（⚠ 不许折成 0 ⇒ §5.60）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试

用法：
    python3 scripts/declared_surface_audit.py
    python3 scripts/declared_surface_audit.py --json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from _declared_vs_measured import (  # noqa: E402  —— 声明解析与归属的唯一真源
    PLAN_DOC_REL,
    UNDECIDABLE_VALUE,
    declared_metric_claim_map,
    parse_declared_claims,
    plan_declaration_zone,
)
from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源

#: ⚠⚠⚥⚠▣ **⚠ 仓内就能算的声明**（⚠ **登记的是【谁算】，不是【算式】** ⇒ ⇒
#: ⚠ **算式永远只有一份**（⚠ 在探针里）⇒ ⇒ **唯一实现不许复制**）
#: ⚠ **格式 = `模块名:函数名`**（⚠ 模块名在 `scripts/` 下 ⇒ ⇒ 函数名只写这一处）
#: ⚠⚠⚥ **入口函数契约**（⚠ 合同测试会验它）——
#: ⚠ ① 签名 `(root)` ⇒ ⇒ 返回 **(值, 错误)**（⚠ 读不到 ⇒ 错误 ⇒ 不许 0）
#: ⚠ ② **纯仓内**（⚠ 不碰真机 / 不碰网络）⇒ ⇒ CI 上跑得出同一个数
#: ⚠ ③ **两机同值**（⚠ 声明是逐机器的 ⇒ ⇒ 若两机可能不同 ⇒ 不许登记）
CI_COMPUTABLE = {
    'bot_pool.bots_declared': 'bot_dispatch_probe:load_bots_declared',
}

#: ⚠ **在册红的分类**（⚠ 按【面名里的旗标】分类 ⇒ ⇒ 不另立一套口径）
#: ⚠ **「声明漂移类」= 面名带 `--fail-on-declaration-drift`**
#: ⚠ ⇒ ⇒ **因为它们的成因在【声明层】** ⇒ ⇒ 面 ③ 盯得住其中【仓内可算】的那部分
RED_CLASS_DECLARATION_DRIFT = 'DECLARATION_DRIFT'
RED_CLASS_OTHER = 'OTHER'

#: ⚠ **门禁基线在仓里的位置**（⚠ **只读** ⇒ ⇒ 不许重建、不许改）
BASELINE_REL = os.path.join('docs', 'GATE-BASELINE.json')


def _read_text(path):
    try:
        with open(path, encoding='utf-8') as fh:
            return fh.read()
    except Exception:
        return None


def _declared_values(plan_path):
    """⚠ **当前口径区里的声明**（⚠ §0.1 ＋ §7）⇒ ⇒ **{路径: {机器: [值, …]}}**。

    ⚠⚠⚥ **同一台机的同一路径可能被写好几处**（⚠ §0.1 一处 · §7 一处）
    ⇒ ⇒ ⚠ **不许「后写的盖掉先写的」** ⇒ ⇒ **全收着**
    ⇒ ⇒ ⇒ **由上层判「这几处一不一致」**（⚠ 声明面自相矛盾 ⇒ 另一类腐）。
    """
    text = _read_text(plan_path)
    if text is None:
        return {}, []
    zone, zones = plan_declaration_zone(text)
    if not zones:
        return {}, []
    out = {}
    for claim in parse_declared_claims(zone):
        slot = out.setdefault(claim['path'], {})
        slot.setdefault(claim['machine'], []).append(claim['value'])
    return out, zones


def _load_probe(root, module_name):
    """⚠ **加载探针模块**（⚠ 只读）⇒ ⇒ **(模块, 错误)**。"""
    path = os.path.join(root, 'scripts', module_name + '.py')
    if not os.path.exists(path):
        return None, '探针模块不存在'
    name = 'wa102_probe_' + module_name
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if not spec or not spec.loader:
            return None, '探针模块加载不了'
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except Exception as exc:
        return None, type(exc).__name__
    return mod, None


def _measure_by_registry(root, spec):
    """⚠ **引探针自己的窄入口**（⚠ 唯一实现不许复制 ⇒ ⇒ 不许在这里重写算式）。

    :param spec: ``'模块名:函数名'`` ⇒ ⇒ ⚠ **函数名只写在登记表那一处**
    :returns: **(值, 错误)** ⇒ ⚠ 读不到 ⇒ 错误 ⇒ ⇒ **不许折成 0**（§5.60）
    """
    module_name, _, func_name = spec.partition(':')
    if not module_name or not func_name:
        return None, '登记项格式不对（要 模块名:函数名）'
    mod, error = _load_probe(root, module_name)
    if mod is None:
        return None, error
    fn = getattr(mod, func_name, None)
    if fn is None:
        return None, '探针里没有 %s' % func_name
    try:
        result = fn(root)
    except Exception as exc:
        return None, type(exc).__name__
    if isinstance(result, tuple) and len(result) == 2:
        value, err = result
        return (None, err) if err else (value, None)
    return result, None


def _compare_declared(declared, measured):
    """⚠ **对账一条声明**（⚠ 逐机器）⇒ ⇒ **(状态, 明细)**。

    ⚠⚠⚥ **五态，不许折**（⚠ §5.60）——
    ⚠ · `INTACT` ⇒ 全部机器的声明值都等于实测值
    ⚠ · `DRIFT` ⇒ ⚠ **有机器的声明是数字、且不等于实测**（⚠ 那是真腐）
    ⚠ · `INCONSISTENT` ⇒ ⚠ **同一台机、同一路径、几处写的不是一个数**（⚠ 声明面自相矛盾）
    ⚠ · `UNJUDGEABLE` ⇒ ⚠ **实测读不到**（⚠ 不可判 ≠ 没坏 ≠ 守住）
    ⚠ · `UNDECLARED` ⇒ ⚠ **这条路径在当前口径区里没被声明**
    ⚠⚠⚥ **「不可判」这个声明值不算漂**（⚠ §5.109：⚠ 它是「这台机读不到」的合法声明态
    ⚠ ⇒ ⇒ 但它也**不许被折成「一致」** ⇒ ⇒ 单列一桶）。
    """
    detail = {'machines': {}, 'drift_machines': [], 'inconsistent_machines': [],
              'unjudgeable_machines': []}
    if measured is None:
        return 'UNJUDGEABLE', detail
    if not declared:
        return 'UNDECLARED', detail
    for machine, values in sorted(declared.items()):
        unique = sorted(set(values), key=lambda v: (type(v).__name__, str(v)))
        detail['machines'][machine] = list(values)
        if len(unique) > 1:
            detail['inconsistent_machines'].append(machine)
        elif unique and all(v == UNDECIDABLE_VALUE for v in unique):
            detail['unjudgeable_machines'].append(machine)
        for value in unique:
            if value != UNDECIDABLE_VALUE and value != measured:
                if machine not in detail['drift_machines']:
                    detail['drift_machines'].append(machine)
    if detail['inconsistent_machines']:
        return 'INCONSISTENT', detail
    if detail['drift_machines']:
        return 'DRIFT', detail
    return 'INTACT', detail


def _accepted_red(root, baseline_rel=BASELINE_REL):
    """⚠ **在册红总账**（⚠ 只读 `docs/GATE-BASELINE.json`）⇒ ⇒ **逐条点名**。

    ⚠⚠⚥ **⚠ 快照必腐**（⚠ 它记的是观测那一刻的退出码）⇒ ⇒
    ⚠ **本面只报「快照里登记了什么」** ⇒ ⇒ **不许据此说「现在还红着」**
    ⚠ ⇒ ⇒ **「现在红不红」只能靠实测**（⚠ §5.152 的实测就是实测出来的）。
    """
    text = _read_text(os.path.join(root, baseline_rel))
    if text is None:
        return {'readable': False, 'error': '读不到门禁基线', 'machines': {},
                'total': 0, 'declaration_drift_total': 0}
    try:
        data = json.loads(text)
    except ValueError as exc:
        return {'readable': False, 'error': '解析门禁基线失败: %s' % exc,
                'machines': {}, 'total': 0, 'declaration_drift_total': 0}
    accepted = data.get('accepted_red')
    if not isinstance(accepted, dict):
        return {'readable': False, 'error': '门禁基线里没有 accepted_red',
                'machines': {}, 'total': 0, 'declaration_drift_total': 0}
    machines = {}
    for machine in sorted(accepted):
        faces = sorted(accepted[machine] or [])
        drift = [f for f in faces if '--fail-on-declaration-drift' in f]
        machines[machine] = {
            'total': len(faces),
            'declaration_drift': len(drift),
            'declaration_drift_faces': drift,
            'faces': faces,
        }
    return {
        'readable': True,
        'error': None,
        'declared_at': data.get('declared_at'),
        'machines': machines,
        'total': sum(m['total'] for m in machines.values()),
        'declaration_drift_total': sum(m['declaration_drift']
                                       for m in machines.values()),
    }


def audit(root=ROOT, plan_rel=PLAN_DOC_REL, baseline_rel=BASELINE_REL):
    """⚠ **只读体检**（⚠ 不写任何东西）⇒ ⇒ **四个面**。"""
    root = Path(root)
    values, zones = _declared_values(os.path.join(root, plan_rel))
    claim_map, errors, claimers = declared_metric_claim_map(str(root))

    declared_paths = set(values)
    claimed = set(claim_map)
    unclaimed = sorted(declared_paths - claimed)
    declared_but_absent = sorted(claimed - declared_paths)
    double_claimed = sorted(p for p, owners in claim_map.items() if len(owners) > 1)

    computable = []
    for path in sorted(CI_COMPUTABLE):
        spec = CI_COMPUTABLE[path]
        measured, error = _measure_by_registry(root, spec)
        declared_here = values.get(path)
        state, detail = _compare_declared(declared_here, measured)
        computable.append({
            'path': path,
            'computed_by': spec,
            'measured': measured,
            'error': error,
            'declared': declared_here,
            'declared_values': detail['machines'],
            'state': state,
            'drift_machines': detail['drift_machines'],
            'inconsistent_machines': detail['inconsistent_machines'],
            'unjudgeable_machines': detail['unjudgeable_machines'],
            'owners': claim_map.get(path, []),
        })

    red = _accepted_red(root, baseline_rel)
    return {
        'provenance': provenance(),
        'summary': {
            'zones': zones,
            'declared_paths': len(declared_paths),
            'claimed_paths': len(claimed),
            'claimer_probes': claimers,
            'unclaimed_paths': len(unclaimed),
            'double_claimed_paths': len(double_claimed),
            'ci_computable_registered': len(CI_COMPUTABLE),
            'ci_computable_checked': len(computable),
            'ci_computable_drift': len([c for c in computable
                                         if c['state'] == 'DRIFT']),
            'ci_computable_inconsistent': len([c for c in computable
                                               if c['state'] == 'INCONSISTENT']),
            'import_errors': [e.get('probe') for e in errors],
            'accepted_red_total': red['total'],
            'accepted_red_declaration_drift': red['declaration_drift_total'],
        },
        'unclaimed': unclaimed,
        'declared_but_absent': declared_but_absent,
        'double_claimed': double_claimed,
        'claim_map': claim_map,
        'ci_computable': computable,
        'accepted_red': red,
    }


def render(data):
    out = []
    s = data['summary']
    out.append('【声明面】体检（只读 · §5.152）')
    out.append('【面 ①：结构面】')
    out.append('  当前口径区：%s' % '、'.join(s['zones']))
    out.append('  声明路径：%d 条 · 认领路径：%d 条 · 认领探针：%d 个'
               % (s['declared_paths'], s['claimed_paths'], s['claimer_probes']))
    out.append('  ⚠ 没人认领的声明：%d 条' % s['unclaimed_paths'])
    out.append('  ⚠ 被两个以上探针认领的：%d 条（⚠ 静默错配）' % s['double_claimed_paths'])
    out.append('')
    out.append('【面 ②：归属面】')
    out.append('  ⚠ 每条声明的主人在归属图里：%d 条路径 · %d 个探针'
               % (len(data['claim_map']), s['claimer_probes']))
    out.append('  ⚠ 完整归属表见 --json（⚠ 面 ③ 的每个条目都带 owners）')
    out.append('')
    out.append('【面 ③：CI 上可算的声明（机器无关）】')
    for c in data['ci_computable']:
        out.append('  · %s —— %s' % (c['path'], c['state']))
        out.append('     ⚠ 声明：%s · 实测：%s · 算式在：%s'
                   % (c['declared_values'], c['measured'], c['computed_by']))
        if c['state'] == 'DRIFT':
            out.append('     ⚠⚠⚥ **漂在：%s**' % '、'.join(c['drift_machines']))
        if c['state'] == 'INCONSISTENT':
            out.append('     ⚠⚠⚥ **这几处写的不一致：%s**'
                       % '、'.join(c['inconsistent_machines']))
        if c['unjudgeable_machines']:
            out.append('     ⚠ 声明成「不可判」的机器：%s（⚠ 那不是漂）'
                       % '、'.join(c['unjudgeable_machines']))
        if c['error']:
            out.append('     ⚠ 算不出来：%s' % c['error'])
    out.append('')
    red = data['accepted_red']
    out.append('【面 ④：在册红总账（快照 · 必腐）】')
    if not red['readable']:
        out.append('  ⚠ %s' % red['error'])
    else:
        out.append('  ⚠ 快照时间：%s' % red['declared_at'])
        for machine in sorted(red['machines']):
            m = red['machines'][machine]
            out.append('  · %s：在册红 %d 条（⚠ 其中声明漂移类 %d 条）'
                       % (machine, m['total'], m['declaration_drift']))
        out.append('  ⇒ ⇒ 合计在册红 %d 条 · 声明漂移类 %d 条'
                   % (red['total'], red['declaration_drift_total']))
        out.append('  ⚠⚠⚥ **「在册红」不是「已知红」，是【没人修】**')
        out.append('  ⚠ **快照必腐** ⇒ ⇒ 「现在红不红」只能靠实测')
    out.append('')
    out.append('【结论】')
    out.append('  ⚠ 「方案是不是腐了」⇒ ⇒ **由各探针各答各的** ⇒ ⇒ '
               '**每个探针只答自己那几条** ⇒ ⇒ **要汇总才知道全貌**')
    out.append('  ⇒ ⇒ **面 ③ 把【仓内可算】的那部分搬到 CI 上 ⇒ ⇒ 那类腐 CI 会响**')
    out.append('  ⚠ **声明是逐机器的** ⇒ ⇒ **探针自己的声明面在 CI 上恒「不可判」**')
    out.append('  ⇒ ⇒ **把它接进 CI 只会是假绿** ⇒ ⇒ **面 ③ 才是机器无关的那一层**')
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「声明面」体检（只读 · §5.152）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
