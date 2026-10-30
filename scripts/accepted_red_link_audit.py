#!/usr/bin/env python3
"""**「在册红账本」体检** —— 「在册红」到底登记了什么（只读 · §5.153）

⚠⚠⚥⚠▣ **主题**（⚠ §5.152 之后的实测）——
⚠ ① **「在册红」不是一个数，是三个数**：
⚠ ⚠ **还红**（⚠ 真事故候选）· ⚠ **已修但没人销账**（⚠ 假账）· ⚠ **新出现还没登记**（⚠ 真事故）
⚠ ⚠ 而账本里**只存了「当时的红」** ⇒ ⇒ **这三个数在数据里分不出来**
⚠ ② **同一个账本里有【两种键拼法】**：
⚠ ⚠ `semantics`（⚠ 活表）用 `探针::旗标` · ⚠ `observed` / `accepted_red` 用 `探针::--mode X 旗标`
⚠ ⚠ ⇒ ⇒ **按字符串直查活表 ⇒ 有条目查空** ⇒ ⇒ **对应关系只藏在代码里**
⚠ ③ **账本里没有「观测时的指纹」** ⇒ ⇒ 「这 45 条现在还红吗」**在数据里无从判断**
⚠ ⚠ ⇒ ⇒ **「已知红」这个说法从根上缺一个必要字段**（⚠ §5.60：⚠ 读不到 ≠ 0 ≠ 不在）

⚠⚠⚥ **四个面**（⚠ 各报各的 ⇒ ⇒ 不许折成一个数）——
| 面 | 问的是 | 能不能在 CI 上判 |
|---|---|---|
| **① 键域面** | 两种拼法怎么对应 · 直查查空几条 · 映射后真断链几条 | ✅ 能 |
| **② 守恒面** | 账本登记的「在册红」＝ 按活表口径重算的「在册红」吗 | ✅ 能 |
| **③ 覆盖面** | 观测覆盖了几个面 · 有没有面从没被测过 | ✅ 能 |
| **④ 时代面** | 每条在册红的「观测指纹」可核吗 | ✅ 能（⚠ 结论多半是「不可核」） |

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **唯一实现不许复制** ⇒ ⇒ **面键引 `gate_semantics_audit.face_key`**（⚠ 不另写一份）

用法：
    python3 scripts/accepted_red_link_audit.py
    python3 scripts/accepted_red_link_audit.py --json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import gate_semantics_audit as gsa  # noqa: E402 —— 面键与重算口径的唯一真源
from _provenance import provenance  # noqa: E402 —— 读数的出处唯一真源

#: ⚠ **面 ① 的两个状态**
KEY_OK = 'OK'
KEY_SPLIT = 'SPLIT_SPELLINGS'
KEY_BROKEN = 'BROKEN'
#: ⚠ **面 ② 的两个状态**
CONSISTENT = 'CONSISTENT'
DRIFT = 'DRIFT'
#: ⚠ **面 ③ 的两个状态**
COVERED = 'COVERED'
UNCOVERED = 'UNCOVERED'
#: ⚠ **面 ④ 的两个状态**
FINGERPRINT_VERIFIABLE = 'VERIFIABLE'
FINGERPRINT_MISSING = 'MISSING'


#: ⚠⚠⚥ **⚠ 面 ① 的第三个状态** —— 登记为红、却**根本没有对应的观测记录**
KEY_NO_OBS = 'NO_OBSERVATION'


def _calls_of(observed, machine):
    """⚠ **取一台机的逐次调用读数** ⇒ ⇒ **读不到 ⇒ 空 dict**（⚠ 不许折成「零个面」）。"""
    section = observed.get(machine)
    if not isinstance(section, dict):
        return {}
    calls = section.get('calls')
    return calls if isinstance(calls, dict) else {}


def face_key_space(semantics, observed, accepted):
    """⚠ **面 ① 键域面** —— ⚠ 两种拼法的对应关系（⚠ 直查 vs 映射）。

    ⚠⚠⚥ **⚠ 这一面存在的理由** ——
    ⚠ **按字符串直查活表 ⇒ 会查空**（⚠ `observed` / `accepted_red` 带 `--mode`，
    ⚠ `semantics` 不带）⇒ ⇒ **对应关系只藏在代码里** ⇒ ⇒ **人查会查空**
    ⇒ ⇒ **所以要把「直查查空」与「映射后仍对不上」分成两个数**
    ⚠ ⚠⚠⚥ **⚠ 「直查查空」不是缺陷**（⚠ 同一面、两种拼法）
    ⚠ ⚠ **⚠ 「映射后仍对不上」才是断链**（⚠ 那是真缺陷）
    """
    sem_keys = set(semantics)
    out = {}
    for machine in sorted(accepted):
        keys = list(accepted.get(machine) or [])
        calls = _calls_of(observed, machine)
        direct_miss = [k for k in keys if k not in sem_keys]
        no_obs = [k for k in keys if k not in calls]
        mapped_miss = []
        for key in keys:
            if key in no_obs:
                continue
            call = calls.get(key) or {}
            face = gsa.face_key(call.get('probe'), call.get('flag'))
            if face not in sem_keys:
                mapped_miss.append(key)
        if mapped_miss:
            state = KEY_BROKEN
        elif no_obs:
            state = KEY_NO_OBS
        elif direct_miss:
            state = KEY_SPLIT
        else:
            state = KEY_OK
        out[machine] = {
            'total': len(keys),
            'direct_hit': len(keys) - len(direct_miss),
            'direct_miss': sorted(direct_miss),
            'mapped_miss': sorted(mapped_miss),
            'no_observation': sorted(no_obs),
            'state': state,
        }
    return out


def face_conservation(semantics, observed, accepted):
    """⚠ **面 ② 守恒面** —— 账本登记的「在册红」＝ 按活表口径重算的「在册红」吗。

    ⚠⚠⚥ **⚠ 口径不许在这里另写一份** ——
    ⚠ **重算必须引 `gate_semantics_audit.accepted_red_calls`**（⚠ 那才是唯一真源）
    ⇒ ⇒ **唯一实现不许复制**（⚠ §5.85「一份事实分成两路」的病）
    ⚠ ⚠ **⚠ 两个方向都不许折成一个数**：
    ⚠ ⚠ `stale` ＝ 登记了、但按活表口径不算红（⚠ 假账）
    ⚠ ⚠ `unregistered` ＝ 按活表口径算红、但账本没登记（⚠ **漏登的真红**）
    """
    out = {}
    for machine in sorted(accepted):
        calls = _calls_of(observed, machine)
        stored = list(accepted.get(machine) or [])
        recomputed = gsa.accepted_red_calls(semantics, calls)
        stale = sorted(set(stored) - set(recomputed))
        unregistered = sorted(set(recomputed) - set(stored))
        state = CONSISTENT if not stale and not unregistered else DRIFT
        out[machine] = {
            'stored': len(stored),
            'recomputed': len(recomputed),
            'stale': stale,
            'unregistered': unregistered,
            'state': state,
        }
    return out


def face_coverage(semantics, observed):
    """⚠ **面 ③ 覆盖面** —— 观测覆盖了几个面 · 有没有面从没被测过。

    ⚠⚠⚥ **⚠ 「调用次数」≠「覆盖的面数」** ——
    ⚠ **同一个面被不同 `--mode` 组合各调一次 ⇒ 调用数会多、面数不会多**
    ⇒ ⇒ **两个数必须分开报**（⚠ 不许折）
    """
    sem_keys = set(semantics)
    out = {}
    for machine in sorted(observed):
        calls = _calls_of(observed, machine)
        covered = set()
        spellings = {}
        for key, call in calls.items():
            call = call or {}
            face = gsa.face_key(call.get('probe'), call.get('flag'))
            covered.add(face)
            spellings.setdefault(face, []).append(key)
        uncovered = sorted(sem_keys - covered)
        duplicates = {k: sorted(v) for k, v in spellings.items() if len(v) > 1}
        out[machine] = {
            'calls': len(calls),
            'faces_total': len(sem_keys),
            'faces_covered': len(covered),
            'uncovered': uncovered,
            'duplicate_spellings': duplicates,
            'state': COVERED if not uncovered else UNCOVERED,
        }
    return out


#: ⚠⚠⚥ **⚠ 观测记录里【应该】带的那个指纹字段名**（⚠ 口径写死在这儿）
FINGERPRINT_FIELD = 'probe_sha256'


def face_era(ledger, observed, accepted):
    """⚠ **面 ④ 时代面** —— 每条在册红的「观测指纹」可核吗。

    ⚠⚠⚥⚠▣ **⚠ 这一面问的是【缺什么】** ——
    ⚠ **活表里**有 `probe_sha256`（⚠ 指向**现在**这份代码）
    ⚠ **观测记录里**有没有同一件事（⚠ 指向**当时**那份代码）？
    ⚠ ⚠⚠⚥ **⚠ 没有 ⇒ ⇒ 「这 45 条现在还红吗」在数据里【无从判断】**
    ⚠ ⚠ ⇒ ⇒ **「已知红」这个说法从根上缺一个必要字段**（⚠ §5.60）
    """
    semantics = ledger.get('semantics') or {}
    sem_has_fp = any(isinstance(v, dict) and v.get(FINGERPRINT_FIELD)
                      for v in semantics.values())
    out = {
        'declared_at': ledger.get('declared_at'),
        'fingerprint_field': FINGERPRINT_FIELD,
        'semantics_has_fingerprint': bool(sem_has_fp),
        'machines': {},
    }
    for machine in sorted(accepted):
        entries = list(accepted.get(machine) or [])
        calls = _calls_of(observed, machine)
        verifiable = []
        missing = []
        for key in entries:
            call = calls.get(key)
            if isinstance(call, dict) and call.get(FINGERPRINT_FIELD):
                verifiable.append(key)
            else:
                missing.append(key)
        out['machines'][machine] = {
            'total': len(entries),
            'fingerprint_verifiable': len(verifiable),
            'fingerprint_missing': len(missing),
            'measured_from': (observed.get(machine) or {}).get('measured_from'),
            'state': (FINGERPRINT_VERIFIABLE if not missing
                      else FINGERPRINT_MISSING),
        }
    return out


def audit(root=ROOT, now=None):
    """⚠ **「在册红账本」体检** ⇒ ⇒ **只产读数 · 不判红**。

    ⚠ `root` 可注入 ⇒ ⇒ **判据才能在临时仓上被测**（⚠ hermetic）
    ⚠ `now` 可注入 ⇒ ⇒ **读数时刻可钉**
    """
    out = {
        'provenance': provenance(now),
        'readable': False,
        'error': '',
        'key_space': {},
        'conservation': {},
        'coverage': {},
        'era': {},
        'summary': {},
    }
    ledger, reason = gsa.read_baseline(str(root))
    if ledger is None:
        out['error'] = '账本读不到：%s' % reason
        return out
    semantics = ledger.get('semantics') or {}
    observed = ledger.get('observed') or {}
    accepted = ledger.get('accepted_red') or {}
    out['readable'] = True
    out['key_space'] = face_key_space(semantics, observed, accepted)
    out['conservation'] = face_conservation(semantics, observed, accepted)
    out['coverage'] = face_coverage(semantics, observed)
    out['era'] = face_era(ledger, observed, accepted)
    stored_total = sum(len(v) for v in accepted.values())
    direct_miss = sum(len(v['direct_miss']) for v in out['key_space'].values())
    mapped_miss = sum(len(v['mapped_miss']) for v in out['key_space'].values())
    stale = sum(len(v['stale']) for v in out['conservation'].values())
    unregistered = sum(len(v['unregistered']) for v in out['conservation'].values())
    fp_missing = sum(v['fingerprint_missing']
                      for v in out['era']['machines'].values())
    out['summary'] = {
        'machines': sorted(accepted),
        'faces_total': len(semantics),
        'stored_total': stored_total,
        'direct_lookup_miss': direct_miss,
        'mapped_lookup_miss': mapped_miss,
        'conservation_stale': stale,
        'conservation_unregistered': unregistered,
        'fingerprint_missing': fp_missing,
    }
    return out


def render(data):
    """⚠ **人读的那一份**（⚠ 各面分开报 ⇒ ⇒ 不许折成一个数）。"""
    out = []
    out.append('【在册红账本】体检（只读 · §5.153）')
    if not data['readable']:
        out.append('  ⚠ %s' % data['error'])
        return '\n'.join(out)
    s = data['summary']
    out.append('【面 ①：键域面】')
    for machine in s['machines']:
        m = data['key_space'][machine]
        out.append('  · %s：在册红 %d 条 · 直查活表命中 %d · 直查查空 %d · '
                   '映射后仍对不上 %d · 无观测记录 %d ⇒ %s'
                   % (machine, m['total'], m['direct_hit'],
                      len(m['direct_miss']), len(m['mapped_miss']),
                      len(m['no_observation']), m['state']))
        for key in m['direct_miss']:
            out.append('     ⚠ 直查查空（⚠ 同一面、另一种拼法）：%s' % key)
        for key in m['mapped_miss']:
            out.append('     ⚠⚠⚥ **映射后仍对不上（⚠ 真断链）：%s**' % key)
    out.append('')
    out.append('【面 ②：守恒面】')
    for machine in s['machines']:
        m = data['conservation'][machine]
        out.append('  · %s：登记 %d 条 · 按活表口径重算 %d 条 ⇒ %s'
                   % (machine, m['stored'], m['recomputed'], m['state']))
        for key in m['stale']:
            out.append('     ⚠ 登记了、但按活表口径不算红（⚠ 假账）：%s' % key)
        for key in m['unregistered']:
            out.append('     ⚠⚠⚥ **算红、但账本没登记（⚠ 漏登的真红）：%s**' % key)
    out.append('')
    out.append('【面 ③：覆盖面】')
    for machine in sorted(data['coverage']):
        m = data['coverage'][machine]
        out.append('  · %s：调用 %d 次 · 覆盖 %d / %d 个面 · 同面多拼法 %d 个 · '
                   '从没被测过的面 %d 个 ⇒ %s'
                   % (machine, m['calls'], m['faces_covered'], m['faces_total'],
                      len(m['duplicate_spellings']), len(m['uncovered']),
                      m['state']))
    out.append('')
    out.append('【面 ④：时代面】')
    era = data['era']
    out.append('  ⚠ 账本声明时间：%s' % era['declared_at'])
    out.append('  ⚠ 活表里带指纹：%s（⚠ 指向【现在】这份代码）'
               % ('是' if era['semantics_has_fingerprint'] else '否'))
    for machine in s['machines']:
        m = era['machines'][machine]
        out.append('  · %s：观测时刻 %s · 在册红 %d 条 · 观测指纹可核 %d · '
                   '缺 %d ⇒ %s'
                   % (machine, m['measured_from'], m['total'],
                      m['fingerprint_verifiable'], m['fingerprint_missing'],
                      m['state']))
    out.append('')
    out.append('【结论】')
    out.append('  ⚠ 「在册红」不是一个数，是三个数：'
               '**还红 / 已修但没人销账 / 新出现还没登记**')
    out.append('  ⚠⚠⚥ 账本只存了「当时的红」⇒ ⇒ '
               '**「现在红不红」在数据里无从判断**（⚠ 只能实测）')
    out.append('  ⚠⚠⚥ 而【观测时的指纹】从来没存过 ⇒ ⇒ '
               '**「已知红」从根上缺一个必要字段**')
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「在册红账本」体检（只读 · §5.153）')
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
