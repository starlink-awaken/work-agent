#!/usr/bin/env python3
"""**「归因链就绪」体检** —— 这条链此刻跑得通吗（只读 · §5.172）

⚠⚠⚥⚠▣⚠▣ **主题（⚠ §5.172 的实测 · 本机两台机各查一遍）** ——
  ⚠ ① **`red_attribution_audit` 要两半输入，而【只有一半真的存在】**
     ⇒ ⇒ **观测那一半**：⚠ §5.171 之后有了（⚠ 每天落一份）
     ⇒ ⇒ **采集那一半**：⚠ **全仓没有任何一处产出它** ⇒ ⇒ **⇒ 它一直是空的**
  ⚠ ② **⚠ 「采集那一半＝读数包目录，它本来就有」—— 这句话是错的**
     ⇒ ⇒ **实测**：⚠ 读数包里 **36 条全是清单里的体检**（⚠ 探针**不在**清单里
       ⇒ ⇒ 清单明文禁止）⇒ ⇒ **⇒ 包里零份探针载荷** ⇒ ⇒ **⇒ 没有一处 `declared_vs_measured`**
  ⚠ ③ **⚠ §5.171 那份新产物里也没有它** ——
     ⇒ ⇒ **⚠「落了产物」≠「产物里有那味原料」**
     ⇒ ⇒ 观测产物存的是**退出码** ＋ 探针的**人读文本**（⚠ 因为 `opt_in_faces` 跑探针
       **不带 `--json`**）⇒ ⇒ **⇒ 没有机器可读的声明面**
  ⚠ ④ **⚠ 本该采集它的那一层，两台机都没排班** ——
     ⇒ ⇒ `declaration_drift_sweep`（⚠ 唯一会带 `--json` 跑探针并解析
       `declared_vs_measured.checks` 的层）⇒ ⇒ **mini 与 MBP 的 crontab 各 0 条**
  ⚠ ⑤ **⚠§5.172 把它补上了**：⚠ `declaration_drift_sweep --collect-dir` ⇒ ⇒ **第一次真的产出**
  ⚠ ⑥ **⚠ 而那份合同测试此前在验一个【谁都不产出】的形状** ⇒ ⇒ **假绿**
     ⇒ ⇒ `tests/test_red_attribution_audit.py` 的夹具注释写着「同实际采集器一致」
       ⇒ ⇒ **⚠ 而那个【实际采集器】此前不存在** ⇒ ⇒ **⇒ 夹具必须真的像它要抓的那个形状**

⚠⚠⚥⚠▣ **四个面**（⚠ 各报各的 ⇒ ⇒ 不许折成一个数）——
| 面 | 问的是 | 状态 |
|---|---|---|
| **① 输入面** | 两半输入在不在 · 读不读得懂 | `PRESENT` / `MISSING` / `UNREADABLE` |
| **② 采集完整面** | 应有几个探针 · 采到几个 · **缺哪几个（逐个点名）** · 形状对不对 | `COMPLETE` / `PARTIAL` / `EMPTY` / `UNJUDGEABLE` |
| **③ 可达面** | 今天红面几条 · **有几条够得着声明面** ⇒ ⇒ **天花板是多少** | `REACHABLE` / `CAPPED` / `NO_REDS` / `UNJUDGEABLE` |
| **④ 缺口面** | 够不着的**逐条点名** ⇒ ⇒ **缺口归谁**（采集侧 / 形态侧） | `NONE` / `BY_COLLECTION` / `BY_SHAPE` / `BOTH` |

⚠⚠⚥ **四态不许折**：`READY` / `PARTIAL` / `BLOCKED` / `UNJUDGEABLE`
  ⚠ **`UNJUDGEABLE` ≠ `READY`** —— ⚠ 输入不齐 ⇒ ⇒ **「归因能不能跑」不可判**
  ⇒ ⇒ **⚠ 不许折成「跑得通」**（⚠ 那是一句假话）
  ⚠ ⚠⚠ **「天花板」是【上限】不是【实际可归因数】**（⚠ 实际能不能判出来还要看那个
  声明面本身 ⇒ ⇒ 那是「红的归因」那条判据的活 ⇒ ⇒ **本体检不重复算它**）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **唯一实现不许复制** ⇒ ⇒ **面键 / 红码口径引 `gate_semantics_audit`**
  ⇒ ⇒ **采集目录怎么读引 `red_attribution_audit`**（⚠ 不另写一份）
  ⇒ ⇒ **探针清单引 `declaration_drift_sweep.probe_names`**（⚠ 从实物推导 ⇒ ⇒ 不可能腐）
⚠ **§4.9**：⚠ 本体检**只并排** ⇒ ⇒ **它读的是【采集器产物】，不是别的体检的输出**

用法：
    python3 scripts/attribution_readiness_audit.py
    python3 scripts/attribution_readiness_audit.py --json
    python3 scripts/attribution_readiness_audit.py --observations obs.json --collect-dir dir/
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import declaration_drift_sweep as dds  # noqa: E402 —— 探针清单的唯一真源
import gate_semantics_audit as gsa  # noqa: E402 —— 面键/红码口径的唯一真源
import red_attribution_audit as raa  # noqa: E402 —— 采集目录与归因理由的唯一真源
from _provenance import provenance  # noqa: E402 —— 读数出处的唯一真源

#: ⚠⚠⚥⚠▣ **⚠ §5.172：两半输入的默认落点**（⚠ 仓外 ⇒ ⇒ 与另两族读数同处）
DEFAULT_OBS_DIR = raa.DEFAULT_OBS_DIR
DEFAULT_COLLECT_ROOT = raa.DEFAULT_COLLECT_ROOT

#: ⚠⚠⚥⚠▣ **四态不许折**
READY = 'READY'
PARTIAL = 'PARTIAL'
BLOCKED = 'BLOCKED'
UNJUDGEABLE = 'UNJUDGEABLE'

#: ⚠ **面 ① 的三态**
PRESENT = 'PRESENT'
MISSING = 'MISSING'
UNREADABLE = 'UNREADABLE'

#: ⚠ **面 ② 的四态**
COMPLETE = 'COMPLETE'
EMPTY = 'EMPTY'

#: ⚠ **面 ③ 的三态 ＋ 一个「没红」**
REACHABLE = 'REACHABLE'
CAPPED = 'CAPPED'
NO_REDS = 'NO_REDS'

#: ⚠ **面 ④ 的三态**
NONE = 'NONE'
BY_COLLECTION = 'BY_COLLECTION'
BY_SHAPE = 'BY_SHAPE'
BOTH = 'BOTH'

#: ⚠⚠⚥⚠▣ **⚠ 缺口的两种归因**（⚠ **不许折** —— ⚠ 责任方不一样 ⇒ ⇒ 处置不一样）
GAP_COLLECTION = 'COLLECTION_MISSING'
GAP_SHAPE = 'NOT_DECLARATION_DRIFT_FACE'
#: ⚠ **理由的正文引归因那条判据**（⚠ 唯一实现不许复制 ⇒ ⇒ 不另写一句话）
GAP_REASON = {
    GAP_COLLECTION: raa.REASON_NO_COLLECT,
    GAP_SHAPE: raa.REASON_NOT_DRIFT_FACE,
}


def collected_probe_names(collect_dir):
    """⚠ **采集目录里采到了哪些探针** ⇒ ⇒ `{探针名: 载荷}`。

    ⚠⚠⚥ **引 `red_attribution_audit._collect_payloads`**（⚠ 采集目录怎么读只有那一份）
      ⇒ ⇒ **⚠ 键口径**：⚠ 那边存的是 `<探针名>.py` ⇒ ⇒ **这里去掉 `.py`** 才与
      ⚠ 探针清单（⚠ `probe_names` ⇒ ⇒ `card_records_probe`）同一个口径
    """
    out = {}
    for key, body in (raa._collect_payloads(collect_dir) or {}).items():
        name = key[:-3] if key.endswith('.py') else key
        out[name] = body
    return out


def expected_probe_names(root=ROOT):
    """⚠ **本机【应该】有哪些探针**（⚠ 引 `declaration_drift_sweep.probe_names`）。

    ⚠⚠⚥ **清单从实物推导**（⚠ `scripts/*_probe.py`）⇒ ⇒ **不可能腐**
      ⇒ ⇒ **⇒ 所以「缺哪几个」是【真缺】而不是【清单漏了】**
    """
    return dds.probe_names(os.path.join(str(root), 'scripts'))


def face_inputs(observations, collect_dir, obs_payload, obs_reason):
    """⚠ **面 ① 输入面** —— ⚠ **两半输入各自在不在**（⚠ 分开报 ⇒ ⇒ 不许折）。"""
    obs_present = bool(observations) and obs_payload is not None
    collect_present = bool(collect_dir) and os.path.isdir(str(collect_dir))
    states = []
    if not observations:
        states.append(MISSING)
    elif not obs_present:
        states.append(UNREADABLE)
    else:
        states.append(PRESENT)
    if not collect_dir:
        states.append(MISSING)
    elif not collect_present:
        states.append(MISSING)
    else:
        states.append(PRESENT)
    if UNREADABLE in states:
        state = UNREADABLE
    elif MISSING in states:
        state = MISSING
    else:
        state = PRESENT
    return {
        'state': state,
        'observations': str(observations) if observations else None,
        'observations_readable': obs_present,
        'observations_reason': obs_reason,
        'observations_machine': (obs_payload or {}).get('machine'),
        'observations_measured_from': ((obs_payload or {}).get('provenance') or {}).get('measured_from'),
        'collect_dir': str(collect_dir) if collect_dir else None,
        'collect_present': collect_present,
        'collect_snapshot': os.path.basename(str(collect_dir)) if collect_dir else None,
    }


def face_collection(root, collect_dir):
    """⚠ **面 ② 采集完整面** —— ⚠ **采到了几个 · 缺哪几个 · 形状对不对**。

    ⚠⚠⚥⚠▣ **⚠ 「缺哪几个」必须逐个点名**（⚠ §5.108 的老规矩：洞不许藏在角落）
      ⇒ ⇒ **⚠ 而「该有几个」是从实物推导的** ⇒ ⇒ **⇒ 差是真差**
    ⚠⚠⚥ **形状**：⚠ 采到的每一份里 **有没有 `declared_vs_measured.checks`**
      ⇒ ⇒ **没有 ⇒ ⇒ 那份采到了空气**（⚠ 归因读到它 ⇒ ⇒ 「没有声明面」⇒ ⇒ 不可判）
    """
    expected = expected_probe_names(root)
    collected = collected_probe_names(collect_dir)
    if not collect_dir or not os.path.isdir(str(collect_dir)):
        return {'state': UNJUDGEABLE, 'expected': sorted(expected),
                'collected': [], 'collected_count': 0,
                'expected_count': len(expected),
                'missing': sorted(expected), 'extra': [],
                'misshaped': [], 'reason': '⚠ 没有采集目录 ⇒ ⇒ 一个探针也没采到'}
    missing = sorted(p for p in expected if p not in collected)
    extra = sorted(p for p in collected if p not in expected)
    misshaped = []
    for name in sorted(collected):
        found = raa._mismatch_paths(collected[name])
        if found is None:
            misshaped.append(name)
    if not collected:
        state = EMPTY
    elif missing or misshaped:
        state = PARTIAL
    else:
        state = COMPLETE
    return {
        'state': state,
        'expected': sorted(expected),
        'collected': sorted(collected),
        'collected_count': len(collected),
        'expected_count': len(expected),
        'missing': missing,
        'extra': extra,
        'misshaped': misshaped,
        'reason': ('⚠ 采集目录在、但一个探针也没采到'
                   if state == EMPTY else ''),
    }


def face_reachability(ledger, obs_payload, collected):
    """⚠ **面 ③ 可达面** —— ⚠ **今天红面里 · 有几条够得着声明面**。

    ⚠⚠⚥⚠▣ **⚠ 这是【上限】，不是【实际可归因数】** ——
      ⚠ **够得着** ＝ ① 这个面是**声明漂移面**（⚠ 别的面形态逐面而异）
        ② **那个探针今天采到了** ③ **采到的那份里真有声明面**
      ⇒ ⇒ **⚠ 实际能不能判出来 ⇒ ⇒ 还要看那个声明面本身**
      ⇒ ⇒ **⇒ 那是「红的归因」那条判据的活** ⇒ ⇒ **⇒ 本体检不重复算它**
      ⇒ ⇒ **⇒ 不许把这个数说成「能归因几条」**（⚠ 那会是一句假话）

    ⚠ **红面口径引 `gate_semantics_audit.accepted_red_calls`**（⚠ 唯一真源）
    """
    semantics = (ledger or {}).get('semantics') or {}
    calls = gsa.observed_calls(obs_payload or {})
    red = gsa.accepted_red_calls(semantics, calls)
    rows = []
    for key in sorted(red):
        call = calls.get(key) or {}
        probe = str(call.get('probe') or '')
        flag = str(call.get('flag') or '')
        body = collected.get(probe)
        if flag != raa.DECLARATION_DRIFT_FLAG:
            gap = GAP_SHAPE
        elif body is None:
            gap = GAP_COLLECTION
        elif raa._mismatch_paths(body) is None:
            gap = GAP_COLLECTION
        else:
            gap = None
        rows.append({'face': key, 'probe': probe, 'flag': flag, 'gap': gap})
    reachable = [row for row in rows if row['gap'] is None]
    if not rows:
        state = NO_REDS
    elif len(reachable) == len(rows):
        state = REACHABLE
    else:
        state = CAPPED
    return {
        'state': state,
        'red_faces': len(rows),
        'ceiling': len(reachable),
        'ceiling_is_upper_bound': True,
        'gaps': len(rows) - len(reachable),
        'rows': rows,
    }


def face_gaps(reach):
    """⚠ **面 ④ 缺口面** —— ⚠ **够不着的那几条逐条点名** ⇒ ⇒ **缺口归谁**。

    ⚠⚠⚥ **两种归因不许折**（⚠ §5.153 的老教训：理由不许折）
      ⚠ `COLLECTION_MISSING` —— ⚠ **采集侧少了一个** ⇒ ⇒ **修采集**
      ⚠ `NOT_DECLARATION_DRIFT_FACE` —— ⚠ **形态逐面而异** ⇒ ⇒ **要逐面写**
    """
    rows = [row for row in (reach.get('rows') or []) if row.get('gap')]
    by_collection = [row for row in rows if row.get('gap') == GAP_COLLECTION]
    by_shape = [row for row in rows if row.get('gap') == GAP_SHAPE]
    if not rows:
        state = NONE
    elif by_collection and by_shape:
        state = BOTH
    elif by_collection:
        state = BY_COLLECTION
    else:
        state = BY_SHAPE
    return {
        'state': state,
        'gaps': len(rows),
        'by_collection': len(by_collection),
        'by_shape': len(by_shape),
        'rows': [{'face': row.get('face'), 'probe': row.get('probe'),
                  'gap': row.get('gap'), 'reason': GAP_REASON.get(row.get('gap'), '')}
                 for row in rows],
    }


def audit(root=ROOT, observations=None, collect_dir=None, obs_dir=DEFAULT_OBS_DIR,
          collect_root=DEFAULT_COLLECT_ROOT, now=None):
    """⚠ **「归因链就绪」体检** ⇒ ⇒ **只产读数 · 不判红**。

    ⚠ **两半输入都可注入** ⇒ ⇒ **判据才能在临时夹具上被测**（⚠ hermetic）
    """
    out = {
        'provenance': provenance(now),
        'verdict': UNJUDGEABLE,
        'detail': '',
        'conditions': [],
        'readable': False,
        'faces': {},
        'summary': {},
    }
    if observations is None:
        observations = raa.latest_observation(obs_dir)
    if collect_dir is None:
        collect_dir = raa.latest_collect_dir(collect_root)

    obs_payload = None
    obs_reason = 'NOT_READ'
    if observations:
        obs_payload, obs_reason = gsa.read_observed(str(observations))
    inputs = face_inputs(observations, collect_dir, obs_payload, obs_reason)

    ledger, ledger_reason = gsa.read_baseline(str(root))
    if ledger is None:
        out['faces'] = {'inputs': inputs}
        out['reason'] = ledger_reason
        out['detail'] = ('⚠ 基线读不到（%s）⇒ ⇒ 「今天有几条红」不可判'
                         '（⚠ 不许折成「没有红」）' % ledger_reason)
        out['conditions'] = ['BASELINE_UNREADABLE']
        return out

    out['readable'] = True
    collected = collected_probe_names(collect_dir)
    collection = face_collection(root, collect_dir)
    reach = face_reachability(ledger, obs_payload, collected)
    gaps = face_gaps(reach)
    out['faces'] = {'inputs': inputs, 'collection': collection,
                    'reachability': reach, 'gaps': gaps}

    conditions = []
    if inputs['state'] == UNREADABLE:
        conditions.append('OBSERVATION_UNREADABLE')
    if inputs['state'] == MISSING:
        conditions.append('INPUT_MISSING')
    if collection['state'] == UNJUDGEABLE:
        conditions.append('COLLECT_DIR_MISSING')
    elif collection['state'] == EMPTY:
        conditions.append('COLLECT_EMPTY')
    elif collection['state'] == PARTIAL:
        conditions.append('COLLECT_PARTIAL')
    if reach['state'] == NO_REDS:
        conditions.append('NO_RED_FACES')
    elif reach['state'] == CAPPED:
        conditions.append('REACHABILITY_CAPPED')
    conditions = sorted(set(conditions))
    out['conditions'] = conditions

    if 'OBSERVATION_UNREADABLE' in conditions or 'BASELINE_UNREADABLE' in conditions:
        out['verdict'] = UNJUDGEABLE
        out['detail'] = ('⚠ 观测产物或基线读不到 ⇒ ⇒ **不可判**'
                         '（⚠ 不许折成「跑得通」）')
    elif 'INPUT_MISSING' in conditions or 'COLLECT_DIR_MISSING' in conditions \
            or 'COLLECT_EMPTY' in conditions:
        out['verdict'] = BLOCKED
        out['detail'] = ('⚠ 归因链的输入不齐 ⇒ ⇒ **跑不起来**'
                         '（⚠ 缺的是哪一半 ⇒ ⇒ 见面 ①）')
    elif reach['state'] == NO_REDS:
        out['verdict'] = PARTIAL
        out['detail'] = ('⚠ 此刻没有红面 ⇒ ⇒ **归因率的分母是 0 ⇒ ⇒ 不可判**'
                         '（⚠ 不许折成「全部可归因」）')
    elif conditions:
        out['verdict'] = PARTIAL
        out['detail'] = ('⚠ 链路跑得通、但有缺口：%s'
                         % ' · '.join(conditions))
    else:
        out['verdict'] = READY
        out['detail'] = ('⚠ 链路跑得通：%d 条红面全部够得着声明面'
                         % reach['red_faces'])

    out['summary'] = {
        'observations': inputs['observations'],
        'collect_dir': inputs['collect_dir'],
        'probes_expected': collection['expected_count'],
        'probes_collected': collection['collected_count'],
        'probes_missing': len(collection['missing']),
        'red_faces': reach['red_faces'],
        'ceiling': reach['ceiling'],
        'gaps': gaps['gaps'],
        'by_collection': gaps['by_collection'],
        'by_shape': gaps['by_shape'],
    }
    return out


def render(data):
    """⚠ **人读的那一份**（⚠ 各面分开报 ⇒ ⇒ 不许折成一个数）。"""
    out = []
    out.append('【归因链就绪】体检（只读 · §5.172）')
    faces = data.get('faces') or {}
    inputs = faces.get('inputs') or {}
    collection = faces.get('collection') or {}
    reach = faces.get('reachability') or {}
    gaps = faces.get('gaps') or {}
    if not data.get('readable'):
        out.append('  ⚠ %s' % data.get('detail'))
        return '\n'.join(out)
    out.append('【面 ①：输入面】')
    out.append('  · 观测产物：%s（⚠ %s）'
               % (inputs.get('observations') or '（没有）',
                  '读得到' if inputs.get('observations_readable') else '⚠ 读不到'))
    out.append('  · 采集目录：%s（⚠ %s · 快照 %s）'
               % (inputs.get('collect_dir') or '（没有）',
                  '在' if inputs.get('collect_present') else '⚠ 不在',
                  inputs.get('collect_snapshot') or '（无）'))
    out.append('')
    out.append('【面 ②：采集完整面】')
    out.append('  · 该有 %d 个探针 · 采到 %d 个 · 缺 %d 个 · 形状不对 %d 个 ⇒ %s'
               % (collection.get('expected_count', 0),
                  collection.get('collected_count', 0),
                  len(collection.get('missing') or []),
                  len(collection.get('misshaped') or []),
                  collection.get('state')))
    for name in collection.get('missing') or []:
        out.append('     ⚠⚠⚥ **缺：%s**（⚠ 采集侧少了一个 ⇒ ⇒ 它那些红面归因不了）' % name)
    for name in collection.get('misshaped') or []:
        out.append('     ⚠⚠⚥ **形状不对：%s**（⚠ 采到了空气 ⇒ ⇒ 没有声明面）' % name)
    for name in collection.get('extra') or []:
        out.append('     ⚠ 多出来的：%s（⚠ 探针清单里已经没有了）' % name)
    out.append('')
    out.append('【面 ③：可达面】')
    if reach.get('state') == NO_REDS:
        out.append('  ⚠ 此刻没有红面 ⇒ ⇒ **分母是 0 ⇒ ⇒ 不可判**（⚠ 不许折成「全部可归因」）')
    else:
        out.append('  · 红面 %d 条 · 够得着声明面的 %d 条 ⇒ ⇒ **天花板 %d**'
                   % (reach.get('red_faces', 0), reach.get('ceiling', 0),
                      reach.get('ceiling', 0)))
        out.append('  ⚠⚠⚥ **天花板是【上限】不是【实际可归因数】**'
                   '（⚠ 实际能不能判出来要看那个声明面本身）')
    out.append('')
    out.append('【面 ④：缺口面】')
    out.append('  · 缺口 %d 条 ⇒ 采集侧 %d · 形态侧 %d ⇒ %s'
               % (gaps.get('gaps', 0), gaps.get('by_collection', 0),
                  gaps.get('by_shape', 0), gaps.get('state')))
    for row in gaps.get('rows') or []:
        out.append('     ⚠ %s ⇒ %s' % (row.get('face'), row.get('reason')))
    out.append('')
    out.append('【结论】')
    out.append('  ⚠ 裁决 = %s' % data.get('verdict'))
    out.append('  ⚠ %s' % data.get('detail'))
    out.append('  ⚠ 条件：%s' % ('、'.join(data.get('conditions') or []) or '（无）'))
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「归因链就绪」体检（只读 · §5.172）')
    parser.add_argument('--observations', default=None,
                        help='⚠ 一份观测产物（⚠ 不给 ⇒ ⇒ 取最新那一份）')
    parser.add_argument('--collect-dir', default=None,
                        help='⚠ 一份采集快照目录（⚠ 不给 ⇒ ⇒ 取最新那一份）')
    parser.add_argument('--obs-dir', default=DEFAULT_OBS_DIR,
                        help='⚠ 观测产物目录（⚠ 仓外）')
    parser.add_argument('--collect-root', default=DEFAULT_COLLECT_ROOT,
                        help='⚠ 采集产物根目录（⚠ 仓外）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--now', default=None)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root, observations=args.observations,
                 collect_dir=args.collect_dir, obs_dir=args.obs_dir,
                 collect_root=args.collect_root, now=args.now)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
