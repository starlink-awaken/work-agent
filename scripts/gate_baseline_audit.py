#!/usr/bin/env python3
"""**「门禁基线」体检** —— 这份基线声明此刻还成不成立（只读 · §5.171）

⚠⚠⚥⚠▣ **主题**（⚠ §5.171 的实测 · 两台机各跑一遍、间隔 9 分钟、逐条一致）——
  ⚠ ① **基线腐了没人知道**：⚠ `docs/GATE-BASELINE.json` 声明于 **2026-10-29**
     ⇒ ⇒ 实测 **5 条老红转绿 ＋ 3 条新红**（⚠ mini）· **5 条转绿 ＋ 2 条新红**（⚠ mbp）
  ⚠ ② **而日常入口里的「在册红账本」体检报的是 `CONSISTENT`** ⇒ ⇒ **假绿**
     ⇒ ⇒ **为什么**：⚠ 那个体检拿基线**自己的**观测快照跟它自己比
     ⇒ ⇒ **⇒ 它永远自洽 ⇒ ⇒ 「有没有腐」这件事在数据里从来没被问过**
  ⚠ ③ **根因不是「没人写判据」** ⇒ ⇒ **是「没人产观测产物」**
     ⇒ ⇒ 能回答这件事的函数（⚠ `gate_semantics_audit.machine_reading`）**早就写好了**
     ⇒ ⇒ **但没有任何调用方喂它今天的观测** ⇒ ⇒ `opt_in_faces --json` 以前只打到 stdout
     ⇒ ⇒ **⇒ 没有「今天」这个输入 ⇒ ⇒ 那条路从来没被走通过**
  ⚠ ④ **同一个洞也卡着 §5.154 那条** ⇒ ⇒ `red_attribution_audit` 需要观测产物
     ⇒ ⇒ 它在清单里永远是 `SKIPPED`

⚠⚠⚥ **四个面**（⚠ 各报各的 ⇒ ⇒ 不许折成一个数）——
| 面 | 问的是 | 能不能在 CI 上判 |
|---|---|---|
| **① 陈旧度面** | 基线声明多久了 · 每台机的观测多久了 · 最新观测产物多久了 | ✅ 能 |
| **② 静态段面** | 基线的「面语义」段与源码推导还对不对得上 | ✅ 能 |
| **③ 今天面** | **比基线更新的那份观测** vs 基线：新红几条 · 该销账几条 | ⚠ **要有一份更新的观测** |
| **④ 内部自洽面** | 基线自己跟自己对不对得上 · 观测段有没有悬空的条目 | ✅ 能 |

⚠⚠⚥ **四态不许折**：`INTACT` / `DRIFT` / `BROKEN` / `UNJUDGEABLE`
  ⚠ **`UNJUDGEABLE` ≠ `INTACT`** —— ⚠ 没有更新的观测 ⇒ ⇒ **「基线有没有腐」不可判**
  ⇒ ⇒ **⚠ 不许折成「没腐」**（⚠ 那是一句假话）
  ⚠⚠⚥ **⚠ 「该销账」与「新红」不是一回事** ⇒ ⇒ **两个数分开报**（⚠ §5.153 的老教训）
  ⇒ ⇒ **⇒ 前者是账务卫生 · 后者是事故候选**

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **唯一实现不许复制** ⇒ ⇒ **面键 / 红码口径 / 重算全部引 `gate_semantics_audit`**
  ⇒ ⇒ **内部守恒引 `accepted_red_link_audit`** ⇒ ⇒ **本文件不另写一份**
⚠ **§4.9**：⚠ 本体检**只并排**（⚠ 逐条点名新红与该销账的）**不做跨体检推论**
  ⇒ ⇒ **它读的是【采集器产物】，不是别的体检的输出**（⚠ 与 `red_attribution_audit` 同型）

用法：
    python3 scripts/gate_baseline_audit.py
    python3 scripts/gate_baseline_audit.py --json
    python3 scripts/gate_baseline_audit.py --observed /path/to/faces-20261101T145644Z.json --json
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import accepted_red_link_audit as arl  # noqa: E402 —— 内部守恒的唯一真源
import gate_semantics_audit as gsa  # noqa: E402 —— 面键/红码口径/重算的唯一真源
from _provenance import parse_moment, provenance  # noqa: E402 —— 出处与时刻解析的唯一真源

#: ⚠ **观测产物那一族的落点**（⚠ 仓外 ⇒ ⇒ 与 `opt_in_faces.py --out-dir` 同一个）
DEFAULT_OBS_DIR = os.path.join(os.path.expanduser('~'), '.local', 'state',
                               'work-agent', 'face-observations')

#: ⚠⚠⚥ **⚠ 陈旧度阈值**（⚠ 超过它 ⇒ ⇒ 这份基线【该刷新了】）
#: ⚠ **为什么是 7 天**：⚠ 每日读数包每天跑 ⇒ ⇒ **最多隔一天就该有一份更新的观测**
#: ⇒ ⇒ **⇒ 一周都没有更新的观测 ⇒ ⇒ 那不是「快照必腐」，那是【链路断了】**
DEFAULT_MAX_AGE_DAYS = 7

#: ⚠⚠⚥ **四态不许折**（⚠ 与 `gate_semantics_audit` / `domain_boundary_audit` 同族）
INTACT = 'INTACT'
DRIFT = 'DRIFT'
BROKEN = 'BROKEN'
UNJUDGEABLE = 'UNJUDGEABLE'

#: ⚠ **面 ① 的三态**
FRESH = 'FRESH'
STALE = 'STALE'
UNKNOWN = 'UNKNOWN'

#: ⚠ **面 ② 的两态**
MATCH = 'MATCH'

#: ⚠ **面 ③ 的两态**
ALIGNED = 'ALIGNED'
NO_FRESH_OBSERVATION = 'NO_FRESH_OBSERVATION'


def _now_moment(now=None):
    """⚠ **「现在」是哪个时刻**（⚠ 引 `_provenance.parse_moment` ⇒ ⇒ 解析口径唯一）。"""
    moment = parse_moment(now)
    if moment is None:
        moment = _dt.datetime.now(_dt.timezone.utc)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=_dt.timezone.utc)
    return moment.astimezone(_dt.timezone.utc)


def _age_days(moment_text, now_moment):
    """⚠ **一个时刻距今多少天**（⚠ 读不到 ⇒ ⇒ `None` ⇒ ⇒ **不许折成 0**）。"""
    moment = parse_moment(moment_text)
    if moment is None:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=_dt.timezone.utc)
    delta = now_moment - moment.astimezone(_dt.timezone.utc)
    return round(delta.total_seconds() / 86400.0, 3)


def observation_machine(payload):
    """⚠ **一份观测是哪台机的**（⚠ 口径与 `gate_semantics_audit.machine_reading` 对齐）。

    ⚠⚠⚥ **⚠ 为什么先取 `machine`** —— ⚠ `machine_reading` 是用 `payload['machine']`
      去查基线里那一段 ⇒ ⇒ **这里必须用同一个键** ⇒ ⇒ 否则「已知在册红」会查空
      ⇒ ⇒ **⇒ 而查空 ⇒ ⇒ 「新红」会把全部当红的算成新的**（⚠ 那是假事故）
    """
    raw = (payload or {}).get('machine')
    if raw:
        return str(raw)
    prov = (payload or {}).get('provenance') or {}
    return str(prov.get('machine_node') or 'unknown')


def observation_moment(payload):
    """⚠ **一份观测是哪个时刻测的**（⚠ 引出处那块 ⇒ ⇒ 不许自己拼）。"""
    prov = (payload or {}).get('provenance') or {}
    return prov.get('measured_from')


def read_observations(obs_dir=DEFAULT_OBS_DIR, paths=None):
    """⚠ **读观测产物** ⇒ ⇒ **只读**（⚠ 读不到就是读不到 ⇒ ⇒ 不许折成「零份」）。

    ⚠ 返回 `(条目列表, 原因)`；⚠ **条目按【最新在前】排**（⚠ 文件名里的时刻戳字典序可排）
    """
    out = []
    if paths:
        for path in paths:
            payload, reason = gsa.read_observed(str(path))
            out.append({'name': os.path.basename(str(path)),
                        'path': str(path), 'payload': payload, 'reason': reason})
        out.sort(key=lambda row: row['name'], reverse=True)
        return out, 'OK'
    base = Path(os.path.expanduser(obs_dir))
    if not base.is_dir():
        return [], 'OBS_DIR_MISSING'
    # ⚠⚠⚥⚠▣ **⚠ 只认 `faces-*.json`** —— ⚠ **`latest.json` 必须被排除**
    #   ⇒ ⇒ ⚠ 原因：⚠ `latest.json` 的字典序在 `faces-*` 【之后】（⚠ `l` > `f`）
    #   ⇒ ⇒ ⚠ **⇒ 而下面按文件名倒序排（最新在前）⇒ ⇒ 它会【排第一】**
    #   ⇒ ⇒ **⇒ 那样每次读到的都是同一份 ⇒ ⇒ 「今天」永远是同一天 ⇒ ⇒ 假绿**
    for path in sorted(base.glob('faces-*.json')):
        if not path.is_file():
            continue
        payload, reason = gsa.read_observed(str(path))
        out.append({'name': path.name, 'path': str(path),
                    'payload': payload, 'reason': reason})
    out.sort(key=lambda row: row['name'], reverse=True)
    return out, 'OK'


def is_newer(new_moment, base_moment):
    """⚠ **「今天」够不够新** —— ⚠ **必须严格更新**。

    ⚠⚠⚥⚠▣ **⚠ 为什么「一样新」也不算** ——
      ⚠ 基线就是用某一份观测造出来的 ⇒ ⇒ **拿那一份回来跟基线比**
      ⇒ ⇒ **比的是它自己** ⇒ ⇒ **那个绿灯不作数**（⚠ 假绿）
      ⇒ ⇒ **⇒ 所以只有【严格更新】的那一份才算「今天」**
    """
    new = parse_moment(new_moment)
    base = parse_moment(base_moment)
    if new is None:
        return False
    if base is None:
        return True
    return new > base


def pick_fresh_observations(ledger, observations):
    """⚠ **每台机取【比基线更新的】最新那一份**（⚠ 取不到 ⇒ ⇒ 那台机不可判）。

    ⚠ **为什么一台机一份就够**：⚠ 同一台机上【更新】的那一份比【更旧】的更真
    ⇒ ⇒ **⇒ 而且多的那些只是历史**（⚠ 留给 `red_attribution_audit` 比两次读）
    """
    observed = ledger.get('observed') or {}
    chosen = {}
    skipped = []
    for row in observations:
        payload = row.get('payload')
        if payload is None:
            skipped.append({'name': row.get('name'), 'reason': row.get('reason'),
                            'why': '⚠ 这份读不到'})
            continue
        machine = observation_machine(payload)
        if machine not in observed:
            skipped.append({'name': row.get('name'), 'machine': machine,
                            'reason': '⚠ 基线里没有这台机的那一段'})
            continue
        base_moment = (observed.get(machine) or {}).get('measured_from')
        if not is_newer(observation_moment(payload), base_moment):
            skipped.append({'name': row.get('name'), 'machine': machine,
                            'reason': '⚠ 不比基线更新（或就是基线自己那一份）'
                                      ' ⇒ ⇒ 比的是自己 ⇒ ⇒ 不算「今天」'})
            continue
        if machine in chosen:
            continue
        chosen[machine] = row
    return chosen, skipped


def dangling_calls(semantics, calls):
    """⚠ **观测段里有、语义段里没有的调用** ⇒ ⇒ **悬空的条目**（⚠ 不许静默）。

    ⚠ **注意 `--mode` 变体不算悬空** —— ⚠ 面键口径**不带 `--mode`**
    ⇒ ⇒ **⇒ 同一个面的两种拼法是同一件事**（⚠ §5.153 的老坑）
    """
    out = []
    for key in sorted(calls or {}):
        call = (calls or {})[key] or {}
        face = gsa.face_key(call.get('probe'), call.get('flag'))
        if face not in (semantics or {}):
            out.append({'key': key, 'probe': call.get('probe'),
                        'flag': call.get('flag'),
                        'reason': '⚠ 这个调用在语义段里没有对应面 ⇒ ⇒ 它是悬空的'})
    return out


def face_freshness(ledger, chosen, now=None):
    """⚠ **面 ① 陈旧度面** —— ⚠ **三条时间戳分开报**（⚠ 不许折成一个「年龄」）。

    ⚠⚠⚥ **⚠ 为什么「陈旧」不改变裁决** ——
      ⚠ 这份基线的用途是「把【已知的老红】与【新事故】分开」
      ⇒ ⇒ **⇒ 只要它与今天的观测还对得上，它就还能用**
      ⇒ ⇒ **⇒ 年龄是【账本卫生】，不是【事故】** ⇒ ⇒ **⇒ 它进 `conditions`，不进裁决**
    """
    now_moment = _now_moment(now)
    max_age = DEFAULT_MAX_AGE_DAYS
    declared = ledger.get('declared_at')
    declared_age = _age_days(declared, now_moment)

    def _state(age):
        if age is None:
            return UNKNOWN
        return FRESH if age <= max_age else STALE

    machines = {}
    for machine in sorted(ledger.get('observed') or {}):
        moment = ((ledger.get('observed') or {}).get(machine) or {}).get('measured_from')
        age = _age_days(moment, now_moment)
        entry = {'measured_from': moment, 'age_days': age, 'state': _state(age)}
        row = (chosen or {}).get(machine)
        if row is not None:
            obs_moment = observation_moment(row.get('payload'))
            obs_age = _age_days(obs_moment, now_moment)
            entry['observation'] = row.get('name')
            entry['observation_measured_from'] = obs_moment
            entry['observation_age_days'] = obs_age
            entry['observation_state'] = _state(obs_age)
        machines[machine] = entry

    states = [entry['state'] for entry in machines.values()]
    states.append(_state(declared_age))
    if STALE in states:
        state = STALE
    elif UNKNOWN in states:
        state = UNKNOWN
    else:
        state = FRESH
    return {'state': state, 'max_age_days': max_age,
            'declared_at': declared, 'declared_age_days': declared_age,
            'declared_state': _state(declared_age),
            'machines': machines}


def face_static(ledger, root=ROOT):
    """⚠ **面 ② 静态段面** —— ⚠ 基线的「面语义」段与源码推导还对不对得上。

    ⚠ **引 `gate_semantics_audit.audit` 那份唯一真源** ⇒ ⇒ 不许自己重推红码。
    """
    audit = gsa.audit(root=str(root))
    baseline = audit.get('baseline') or {}
    counts = audit.get('counts') or {}
    drifted = list(baseline.get('faces_drifted') or [])
    missing = list(baseline.get('faces_missing') or [])
    extra = list(baseline.get('faces_extra') or [])
    state = MATCH if not (drifted or missing or extra) else DRIFT
    return {'state': state,
            'drifted': drifted, 'missing': missing, 'extra': extra,
            'faces_declared': baseline.get('faces_declared'),
            'baseline_match': counts.get('baseline_match'),
            'baseline_drift': counts.get('baseline_drift'),
            'baseline_missing': counts.get('baseline_missing'),
            'baseline_extra': counts.get('baseline_extra')}


def face_today(ledger, chosen, semantics):
    """⚠ **面 ③ 今天面** —— ⚠ **比基线更新的那份观测** vs 基线。

    ⚠⚠⚥ **⚠ 三个数分开报，不许折** ——
      ⚠ **在册红**（⚠ 基线登记过的）· ⚠ **新出现的红**（⚠ **事故候选**）· ⚠ **已经不红**（⚠ **该销账**）
      ⇒ ⇒ **引 `gate_semantics_audit.machine_reading` 那份唯一真源** ⇒ ⇒ 不许自己重算红码
    """
    out = {'state': NO_FRESH_OBSERVATION, 'machines': {}, 'skipped': []}
    for machine in sorted(chosen or {}):
        row = chosen[machine]
        reading = gsa.machine_reading(row.get('payload'), semantics, ledger)
        out['machines'][machine] = {
            'observation': row.get('name'),
            'measured_from': observation_moment(row.get('payload')),
            'calls': reading.get('calls'),
            'now_red': reading.get('now_red') or [],
            'new_red': reading.get('new_red') or [],
            'no_longer_red': reading.get('no_longer_red') or [],
            'unknown_codes': reading.get('unknown_codes') or [],
        }
    if out['machines']:
        out['state'] = ALIGNED
    return out


def face_internal(ledger):
    """⚠ **面 ④ 内部自洽面** —— ⚠ 基线自己跟自己对不对得上。

    ⚠ **引 `accepted_red_link_audit` 那两份唯一真源**（⚠ 守恒 ＋ 覆盖面）
      ⇒ ⇒ **⚠ 守恒面拿的是基线【自己】的观测 ⇒ ⇒ 它天生自洽**
      ⇒ ⇒ **⇒ 所以它答的不是「有没有腐」** ⇒ ⇒ **⇒ 那是面 ③ 的活**
    """
    semantics = ledger.get('semantics') or {}
    observed = ledger.get('observed') or {}
    accepted = ledger.get('accepted_red') or {}
    conservation = arl.face_conservation(semantics, observed, accepted)
    coverage = arl.face_coverage(semantics, observed)
    dangling = {}
    for machine in sorted(observed):
        calls = (observed.get(machine) or {}).get('calls') or {}
        dangling[machine] = dangling_calls(semantics, calls)
    states = [entry.get('state') for entry in conservation.values()]
    if any(entry.get('uncovered') for entry in coverage.values()):
        states.append(DRIFT)
    if any(dangling.values()):
        states.append(DRIFT)
    state = arl.CONSISTENT if all(s == arl.CONSISTENT for s in states) else DRIFT
    return {'state': state, 'conservation': conservation,
            'coverage': coverage, 'dangling_calls': dangling}


def audit(root=ROOT, obs_dir=DEFAULT_OBS_DIR, observed_paths=None, now=None,
          max_age_days=None):
    """⚠ **「门禁基线」体检** ⇒ ⇒ **只产读数 · 不判红**。

    ⚠ `root` / `obs_dir` / `observed_paths` / `now` 都可注入
      ⇒ ⇒ **判据才能在临时夹具上被测**（⚠ hermetic）
    """
    out = {
        'provenance': provenance(now),
        'verdict': UNJUDGEABLE,
        'detail': '',
        'conditions': [],
        'readable': False,
        'reason': '',
        'faces': {},
        'summary': {},
    }
    ledger, reason = gsa.read_baseline(str(root))
    if ledger is None:
        out['reason'] = reason
        out['verdict'] = BROKEN
        out['detail'] = ('⚠ 基线读不到（%s）⇒ ⇒ 「在册红」无据 ⇒ ⇒ '
                         '**不可判 ≠ 没坏**' % reason)
        out['conditions'] = ['BASELINE_UNREADABLE']
        return out
    out['readable'] = True
    out['reason'] = reason

    semantics = ledger.get('semantics') or {}
    observations, obs_reason = read_observations(obs_dir, observed_paths)
    chosen, skipped = pick_fresh_observations(ledger, observations)

    freshness = face_freshness(ledger, chosen, now)
    if max_age_days is not None:
        freshness['max_age_days'] = max_age_days
    static = face_static(ledger, root)
    today = face_today(ledger, chosen, semantics)
    today['skipped'] = skipped
    internal = face_internal(ledger)
    out['faces'] = {'freshness': freshness, 'static': static,
                    'today': today, 'internal': internal}

    # ⚠⚠⚥ **⚠ 多个毛病不许折成一个** ⇒ ⇒ **全部列出来**
    conditions = []
    if static['state'] != MATCH:
        conditions.append('STATIC_DRIFT')
    if internal['state'] != arl.CONSISTENT:
        conditions.append('INTERNAL_DRIFT')
    new_red_total = 0
    stale_accounts_total = 0
    for machine in sorted(today['machines']):
        new_red_total += len(today['machines'][machine]['new_red'])
        stale_accounts_total += len(today['machines'][machine]['no_longer_red'])
    if today['state'] == NO_FRESH_OBSERVATION:
        conditions.append('NO_FRESH_OBSERVATION')
    else:
        if new_red_total:
            conditions.append('NEW_RED')
        if stale_accounts_total:
            conditions.append('ACCOUNTS_STALE')
    if freshness['state'] == STALE:
        conditions.append('FRESHNESS_STALE')
    conditions = sorted(set(conditions))
    out['conditions'] = conditions

    if 'STATIC_DRIFT' in conditions or 'INTERNAL_DRIFT' in conditions \
            or 'NEW_RED' in conditions or 'ACCOUNTS_STALE' in conditions:
        out['verdict'] = DRIFT
        parts = []
        if static['state'] != MATCH:
            parts.append('静态段漂 %d'
                         % (len(static['drifted']) + len(static['missing'])))
        if internal['state'] != arl.CONSISTENT:
            parts.append('内部不自洽')
        if new_red_total:
            parts.append('新红 %d（⚠ 事故候选）' % new_red_total)
        if stale_accounts_total:
            parts.append('该销账 %d（⚠ 账务卫生）' % stale_accounts_total)
        out['detail'] = '⚠ 与现状对不上：%s' % ' · '.join(parts)
    elif 'NO_FRESH_OBSERVATION' in conditions:
        out['verdict'] = UNJUDGEABLE
        out['detail'] = ('⚠ 没有比基线更新的观测 ⇒ ⇒ 「基线有没有腐」'
                         '**不可判**（⚠ 不许折成「没腐」）')
    else:
        out['verdict'] = INTACT
        out['detail'] = ('⚠ 基线与更新的观测对得上：新红 0 · 该销账 %d'
                         % stale_accounts_total)

    out['summary'] = {
        'machines_in_baseline': sorted(ledger.get('observed') or {}),
        'machines_judged_today': sorted(today['machines']),
        'faces_declared': len(semantics),
        'observation_files': len(observations),
        'new_red': new_red_total,
        'accounts_stale': stale_accounts_total,
        'declared_age_days': freshness['declared_age_days'],
        'max_age_days': freshness['max_age_days'],
    }
    return out


def render(data):
    """⚠ **人读的那一份**（⚠ 各面分开报 ⇒ ⇒ 不许折成一个数）。"""
    out = []
    out.append('【门禁基线】体检（只读 · §5.171）')
    if not data.get('readable'):
        out.append('  ⚠ %s' % data.get('detail'))
        return '\n'.join(out)
    faces = data.get('faces') or {}
    fresh = faces.get('freshness') or {}
    static = faces.get('static') or {}
    today = faces.get('today') or {}
    internal = faces.get('internal') or {}
    out.append('【面 ①：陈旧度面】')
    out.append('  · 基线声明 %s（距今 %s 天 · 阈值 %s 天 ⇒ %s）'
               % (fresh.get('declared_at'), fresh.get('declared_age_days'),
                  fresh.get('max_age_days'), fresh.get('declared_state')))
    for machine in sorted(fresh.get('machines') or {}):
        entry = fresh['machines'][machine]
        line = ('  · %s：观测 %s（距今 %s 天 ⇒ %s）'
                % (machine, entry.get('measured_from'), entry.get('age_days'),
                   entry.get('state')))
        if entry.get('observation'):
            line += (' · 最新观测产物 %s（距今 %s 天 ⇒ %s）'
                     % (entry.get('observation'),
                        entry.get('observation_age_days'),
                        entry.get('observation_state')))
        out.append(line)
    out.append('')
    out.append('【面 ②：静态段面】')
    out.append('  · 声明面 %s 个 · 对得上 %s · 漂了 %d · 漏了 %d · 多出 %d ⇒ %s'
               % (static.get('faces_declared'), static.get('baseline_match'),
                  len(static.get('drifted') or []), len(static.get('missing') or []),
                  len(static.get('extra') or []), static.get('state')))
    for key in static.get('drifted') or []:
        out.append('     ⚠ 漂了：%s' % key)
    for key in static.get('missing') or []:
        out.append('     ⚠ 基线里没有这一面：%s' % key)
    for key in static.get('extra') or []:
        out.append('     ⚠ 基线里多出这一面（源码里已经没有了）：%s' % key)
    out.append('')
    out.append('【面 ③：今天面】')
    if not today.get('machines'):
        out.append('  ⚠ %s' % (today.get('state') or NO_FRESH_OBSERVATION))
        for row in today.get('skipped') or []:
            out.append('     · %s：%s' % (row.get('name'), row.get('reason')))
    for machine in sorted(today.get('machines') or {}):
        entry = today['machines'][machine]
        out.append('  · %s（观测 %s · %s）：此刻红 %d · 新出现 %d · 已经不红 %d'
                   % (machine, entry.get('observation'),
                      entry.get('measured_from'), len(entry.get('now_red') or []),
                      len(entry.get('new_red') or []),
                      len(entry.get('no_longer_red') or [])))
        for key in entry.get('new_red') or []:
            out.append('     ⚠⚠⚥ **新出现的红（⚠ 事故候选）：%s**' % key)
        for key in entry.get('no_longer_red') or []:
            out.append('     ⚠ 已经不红（⚠ 该销账）：%s' % key)
        for row in entry.get('unknown_codes') or []:
            out.append('     ⚠ 码不认识：%s（%s）'
                       % (row.get('key'), row.get('reason')))
    out.append('')
    out.append('【面 ④：内部自洽面】')
    for machine in sorted(internal.get('conservation') or {}):
        entry = internal['conservation'][machine]
        out.append('  · %s：登记 %d · 按活表口径重算 %d ⇒ %s'
                   % (machine, entry.get('stored'), entry.get('recomputed'),
                      entry.get('state')))
        for key in entry.get('stale') or []:
            out.append('     ⚠ 登记了、但按活表口径不算红（⚠ 假账）：%s' % key)
        for key in entry.get('unregistered') or []:
            out.append('     ⚠⚠⚥ 算红、但账本没登记（⚠ 漏登的真红）：%s' % key)
    for machine in sorted(internal.get('dangling_calls') or {}):
        for row in internal['dangling_calls'][machine]:
            out.append('  · %s：悬空的调用 %s（%s）'
                       % (machine, row.get('key'), row.get('reason')))
    out.append('')
    out.append('【结论】')
    out.append('  ⚠ 裁决 = %s' % data.get('verdict'))
    out.append('  ⚠ %s' % data.get('detail'))
    out.append('  ⚠ 条件：%s' % ('、'.join(data.get('conditions') or []) or '（无）'))
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「门禁基线」体检（只读 · §5.171）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--obs-dir', default=DEFAULT_OBS_DIR,
                        help='⚠ 观测产物目录（⚠ 仓外）')
    parser.add_argument('--observed', action='append', default=[],
                        help='⚠ 显式指定一份观测产物（⚠ 可重复）')
    parser.add_argument('--max-age-days', type=int, default=None)
    parser.add_argument('--now', default=None)
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root, obs_dir=args.obs_dir,
                 observed_paths=args.observed or None, now=args.now,
                 max_age_days=args.max_age_days)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
