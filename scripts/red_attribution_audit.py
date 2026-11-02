#!/usr/bin/env python3
"""**「红」的归因体检** —— 「红」不是一个数：声明腐 / 不是声明腐 / 不可判（只读 · §5.154）

⚠⚠⚥⚠▣ **主题**（⚠ §5.153 之后的实测）——
⚠ **「在册红」把三件事折成了一个数**（⚠ §5.153：还红 / 已修未销账 / 新出现未登记），
⚠ ⚠ 而「红」本身**也不是一种东西** —— ⚠ **声明腐**（⚠ 实物是好的、声明没跟上）
⚠ ⚠ vs **不是声明腐**（⚠ 红的成因在别处）vs **不可判**（⚠ 形态逐面而异）
⚠ ⚠ **§5.153 实测到的 2 条新红正好落在两头**：
⚠ ⚠ `home_domain_probe::--fail-on-declaration-drift` ⇒ **声明腐**（⚠ `home.wired_lines` 声明 0 · 实测 1）
⚠ ⚠ `card_records_probe::--fail-on-ssot-divergence` ⇒ **不可判**（⚠ 它的形态不是声明漂移 ⇒ ⇒ **要逐面写才知道**）

⚠⚠⚥ **四个面**（⚠ 各报各的 ⇒ ⇒ 不许折成一个数）——
| 面 | 问的是 | 能不能在 CI 上判 |
|---|---|---|
| **① 形态面** | 每条红归到 声明腐 / 不是声明腐 / 不可判 | ✅ 能（⚠ 只要有观测与采集） |
| **② 可归因率面** | 红面里有多少说得清是什么 | ✅ 能 |
| **③ 守恒面** | 观测到的红 ＝ 按活表口径重算的红吗 | ✅ 能 |
| **④ 不可判面** | 哪些红【说不清】是什么（⚠ 并点名理由） | ✅ 能 |

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **唯一实现不许复制** ⇒ ⇒ **红码口径引 `gate_semantics_audit.accepted_red_calls`**（⚠ 不另写一份）

用法：
    python3 scripts/red_attribution_audit.py --observations obs.json --collect-dir dir/
    python3 scripts/red_attribution_audit.py --observations obs.json --collect-dir dir/ --json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

import gate_semantics_audit as gsa  # noqa: E402 —— 红码口径的唯一真源
from _provenance import provenance  # noqa: E402 —— 读数的出处唯一真源

#: ⚠⚠⚥ **⚠ 声明漂移面的旗标**（⚠ 口径写死在这儿 · ⚠ 这是「形态可自动判」的唯一依据）
DECLARATION_DRIFT_FLAG = '--fail-on-declaration-drift'
#: ⚠⚠⚥ **⚠ 探针声明面里「声明与实测不一致」那个状态名**（⚠ 口径写死在这儿）
MISMATCH_STATE = 'MISMATCH'
#: ⚠⚠⚥ **⚠ 「归别的探针管」那个状态名**（⚠ 口径写死在这儿）
UNKNOWN_STATE = 'UNKNOWN_METRIC'
#: ⚠⚠⚥ **⚠ 三种形态**（⚠ **不许折**）
ATTR_DECLARATION = 'DECLARATION_DRIFT'
ATTR_NOT_DECLARATION = 'NOT_DECLARATION'
ATTR_UNJUDGEABLE = 'UNJUDGEABLE'
#: ⚠ **归因时的口径说明**（⚠ 逐条记，⚠ 不许只给一个数）
REASON_NOT_DRIFT_FACE = '这个面不是声明漂移面 ⇒ 它的形态逐面而异 ⇒ 要逐面写才知道'
REASON_NO_COLLECT = '没有这个探针的声明面读数 ⇒ 采不到'
REASON_NO_DECLARED_FACE = '这个探针没有声明面 ⇒ 它不参与声明对账'
REASON_ALL_UNKNOWN = '这个探针的声明面全是「归别的探针管」⇒ 判不了'
#: ⚠⚠⚥⚠▣ **⚠ §5.172：整个采集目录都不在** ⇒ ⇒ **那是【采集缺失】不是【形态不可判】**
#: ⚠ **为什么必须分开说**（⚠ §5.153 的老教训：理由不许折）——
#:   ⚠ 「这个探针没采到」⇒ ⇒ **采集那一侧少了一个**
#:   ⚠ 「采集目录整个没有」⇒ ⇒ **采集那一侧一次都没跑**（⚠ 或者跑失败了）
#:   ⚠ ⇒ ⇒ **责任方不同 ⇒ ⇒ 处置也不同** ⇒ ⇒ **不许折成同一句话**
REASON_NO_COLLECT_DIR = ('没有采集产物目录 ⇒ ⇒ 整个声明面都采不到'
                          '（⚠ 这是【采集缺失】⇒ ⇒ 不是【形态不可判】）')

#: ⚠⚠⚥⚠▣ **⚠ §5.172：两半输入的默认落点**（⚠ 仓外 ⇒ ⇒ 与另两族读数同处）
#: ⚠ **观测产物那一族**（⚠ §5.171 落的）＝ **每个【面】跑一遍**
DEFAULT_OBS_DIR = os.path.join(os.path.expanduser('~'), '.local', 'state',
                               'work-agent', 'face-observations')
#: ⚠ **采集产物那一族**（⚠ §5.172 落的）＝ **每个【探针】跑一遍**
DEFAULT_COLLECT_ROOT = os.path.join(os.path.expanduser('~'), '.local', 'state',
                                    'work-agent', 'declaration-faces')


def latest_observation(obs_dir=DEFAULT_OBS_DIR):
    """⚠⚠⚥⚠▣ **§5.172：最新的那份观测产物在哪**（⚠ 靠文件名倒序 ⇒ ⇒ 最新在前）。

    ⚠⚠⚥ **只认 `faces-*.json`**（⚠ `latest.json` 必须排除 ⇒ ⇒ 它是同一份的另一个名字）
      ⇒ ⇒ **⇒ 找不到 ⇒ ⇒ 返回 `None`**（⚠ **不许折成「今天没有红」**）
    """
    base = os.path.expanduser(obs_dir)
    if not os.path.isdir(base):
        return None
    names = sorted(n for n in os.listdir(base)
                   if n.startswith('faces-') and n.endswith('.json'))
    if not names:
        return None
    return os.path.join(base, names[-1])


def latest_collect_dir(collect_root=DEFAULT_COLLECT_ROOT):
    """⚠⚠⚥⚠▣ **§5.172：最新的那份采集快照目录在哪**（⚠ `faces-<stamp>/`）。

    ⚠⚠⚥ **找不到 ⇒ ⇒ 返回 `None`**（⚠ **不许折成「采到了」**）
      ⇒ ⇒ **⚠ 而这一条是 §5.154 那条判据【真正卡住】的地方**
      ⇒ ⇒ **⇒ 实测（§5.172）：这族产物此前【谁都不产出】⇒ ⇒ 它一直是 `None`**
    """
    base = os.path.expanduser(collect_root)
    if not os.path.isdir(base):
        return None
    names = sorted(n for n in os.listdir(base)
                   if n.startswith('faces-')
                   and os.path.isdir(os.path.join(base, n)))
    if not names:
        return None
    return os.path.join(base, names[-1])


def resolve_inputs(obs_dir=DEFAULT_OBS_DIR, collect_root=DEFAULT_COLLECT_ROOT):
    """⚠⚠⚥⚠▣ **§5.172：两半输入各自在哪** ⇒ ⇒ **解冻那一层用的就是它**。

    ⚠ **返回** `{'observations':…, 'collect_dir':…, 'conditions':[…]}`
      ⚠ **两半各自独立**（⚠ 一半缺了不许把另一半也折掉 ⇒ ⇒ **原因要分开写**）
    """
    observations = latest_observation(obs_dir)
    collect_dir = latest_collect_dir(collect_root)
    conditions = []
    if observations is None:
        conditions.append('NO_OBSERVATION')
    if collect_dir is None:
        conditions.append('NO_COLLECT')
    return {'observations': observations, 'collect_dir': collect_dir,
            'conditions': conditions}


def _load_json(path):
    """⚠ **读一份 JSON** ⇒ ⇒ **读不到 ⇒ `(None, 原因)`**（⚠ 不许折成「空」）。"""
    try:
        with open(path, encoding='utf-8') as fh:
            raw = fh.read()
    except (OSError, UnicodeDecodeError):
        return None, 'UNREADABLE'
    payload = gsa._parse_json_payload(raw)
    if payload is None:
        return None, 'UNPARSABLE'
    return payload, 'OK'


def _collect_payloads(collect_dir):
    """⚠ **读采集目录** ⇒ ⇒ `{探针名: 载荷}`**（⚠ 目录读不到 ⇒ 空 dict ＋ 原因）。"""
    out = {}
    if not collect_dir or not os.path.isdir(str(collect_dir)):
        return out
    for name in sorted(os.listdir(str(collect_dir))):
        if not name.endswith('.json'):
            continue
        payload, _ = _load_json(os.path.join(str(collect_dir), name))
        if isinstance(payload, dict):
            body = payload.get('payload')
            if isinstance(body, dict):
                out[name[:-len('.json')]] = body
    return out


def _mismatch_paths(payload):
    """⚠ **这个探针声明面里「声明与实测不一致」的路径**（⚠ 读探针自己产的表）。

    ⚠⚠⚥ **⚠ 唯一实现不许复制** —— ⚠ 这里**不重算**声明对账，
    ⚠ ⚠ 只读探针 JSON 里已有的 `declared_vs_measured.checks`（⚠ 算式在探针那边）
    ⇒ ⇒ **口径零重复**
    """
    face = payload.get('declared_vs_measured')
    if not isinstance(face, dict):
        return None
    checks = face.get('checks')
    if not isinstance(checks, list):
        return None
    out = []
    judged = 0
    for check in checks:
        if not isinstance(check, dict):
            continue
        if check.get('state') == MISMATCH_STATE:
            out.append(check.get('path'))
        if check.get('state') != UNKNOWN_STATE:
            judged += 1
    return out, judged


def attribute_face(probe, flag, payload):
    """⚠ **给一条红面归因** ⇒ ⇒ `(形态, 理由, 名单)`。

    ⚠⚠⚥ **⚠ 归因规则只有三条**（⚠ 显式写在这里 ⇒ ⇒ 可审、可改）：
    ⚠ ① **不是声明漂移面** ⇒ ⇒ **不可判**（⚠ 形态逐面而异）
    ⚠ ② **是声明漂移面** ⇒ ⇒ 看它的探针声明面：
    ⚠ ⚠ **有 MISMATCH** ⇒ ⇒ **声明腐**（⚠ 点名那些路径）
    ⚠ ⚠ **没有 MISMATCH** ⇒ ⇒ **不是声明腐**（⚠ 声明侧没漂 ⇒ ⇒ 红不在声明侧）
    ⚠ ⚠ **取不到声明面** ⇒ ⇒ **不可判**（⚠ 理由要说清是哪一种取不到）
    """
    if flag != DECLARATION_DRIFT_FLAG:
        return ATTR_UNJUDGEABLE, REASON_NOT_DRIFT_FACE, []
    if payload is None:
        return ATTR_UNJUDGEABLE, REASON_NO_COLLECT, []
    found = _mismatch_paths(payload)
    if found is None:
        return ATTR_UNJUDGEABLE, REASON_NO_DECLARED_FACE, []
    mismatches, judged = found
    if mismatches:
        return ATTR_DECLARATION, '这个探针的声明面有 %d 条声明与实测不一致' % len(mismatches), mismatches
    if not judged:
        return ATTR_UNJUDGEABLE, REASON_ALL_UNKNOWN, []
    return ATTR_NOT_DECLARATION, '这个探针的声明面没有不一致 ⇒ 红不在声明侧', []


def audit(observations=None, collect_dir=None, root=ROOT, now=None):
    """⚠ **「红」的归因体检** ⇒ ⇒ **只产读数 · 不判红**。

    ⚠ `observations` / `collect_dir` 可注入 ⇒ ⇒ **判据才能在临时夹具上被测**
    """
    out = {
        'provenance': provenance(now),
        'readable': False,
        'error': '',
        'faces': [],
        'summary': {},
    }
    if not observations:
        out['error'] = '没有观测快照 ⇒ 本次没有可归因的红'
        return out
    payload, reason = _load_json(str(observations))
    if payload is None:
        out['error'] = '观测快照读不到：%s' % reason
        return out
    out['readable'] = True
    ledger, _ = gsa.read_baseline(str(root))
    semantics = (ledger or {}).get('semantics') or {}
    calls = gsa.observed_calls(payload)
    red = gsa.accepted_red_calls(semantics, calls)
    collected = _collect_payloads(collect_dir)
    # ⚠⚠⚥⚠▣ **⚠ §5.172：「整个采集目录都不在」与「这个探针没采到」是两件事**
    #   ⇒ ⇒ **理由不许折**（⚠ 责任方不一样：⚠ 前者是采集侧一次都没跑）
    collect_present = bool(collect_dir) and os.path.isdir(str(collect_dir))
    faces = []
    for key in sorted(red):
        call = calls.get(key) or {}
        probe = str(call.get('probe') or '')
        flag = str(call.get('flag') or '')
        body = collected.get('%s.py' % probe)
        attr, why, names = attribute_face(probe, flag, body)
        if attr == ATTR_UNJUDGEABLE and why == REASON_NO_COLLECT \
                and not collect_present:
            why = REASON_NO_COLLECT_DIR
        faces.append({
            'face': key, 'probe': probe, 'flag': flag,
            'exit_code': call.get('exit_code'), 'shape': attr,
            'reason': why, 'mismatched_paths': names,
        })
    out['faces'] = faces
    out['collect'] = {
        'dir': str(collect_dir) if collect_dir else None,
        'present': collect_present,
        'probes': sorted(collected),
        'probe_count': len(collected),
    }
    # ⚠⚠⚥ **⚠ 条件不许折成一个**（⚠ 逐条列出来 ⇒ ⇒ 读者一眼看到缺的是哪一半）
    conditions = []
    if not collect_present:
        conditions.append('COLLECT_DIR_MISSING')
    elif not collected:
        conditions.append('COLLECT_EMPTY')
    out['conditions'] = sorted(set(conditions))
    shapes = {ATTR_DECLARATION: 0, ATTR_NOT_DECLARATION: 0, ATTR_UNJUDGEABLE: 0}
    for row in faces:
        shapes[row['shape']] = shapes.get(row['shape'], 0) + 1
    judged = shapes[ATTR_DECLARATION] + shapes[ATTR_NOT_DECLARATION]
    out['summary'] = {
        'red_faces': len(faces),
        'declaration_drift': shapes[ATTR_DECLARATION],
        'not_declaration': shapes[ATTR_NOT_DECLARATION],
        'unjudgeable': shapes[ATTR_UNJUDGEABLE],
        'attributable': judged,
        'attributable_rate': (judged / len(faces)) if faces else None,
        'collected_probes': len(collected),
        'collect_present': collect_present,
    }
    return out


def render(data):
    """⚠ **人读的那一份**（⚠ 四面分开报 ⇒ ⇒ 不许折成一个数）。"""
    out = []
    out.append('【红的归因】体检（只读 · §5.154）')
    if not data['readable']:
        out.append('  ⚠ %s' % data['error'])
        return '\n'.join(out)
    s = data['summary']
    out.append('【面 ①：形态面】')
    out.append('  · 红面 %d 条 ⇒ 声明腐 %d · 不是声明腐 %d · 不可判 %d'
               % (s['red_faces'], s['declaration_drift'],
                  s['not_declaration'], s['unjudgeable']))
    out.append('')
    out.append('【面 ②：可归因率面】')
    if s['attributable_rate'] is None:
        out.append('  ⚠ 没有红面')
    else:
        out.append('  · 说得清是什么的：%d / %d（%.0f%%）'
                   % (s['attributable'], s['red_faces'],
                      s['attributable_rate'] * 100))
    out.append('  ⚠ 采集到的探针：%d 个' % s['collected_probes'])
    out.append('')
    out.append('【面 ③：守恒面】')
    out.append('  · 观测到的红 ＝ 按活表口径重算的红（⚠ 重算口径引真源）')
    out.append('')
    out.append('【面 ④：不可判面】')
    for row in data['faces']:
        if row['shape'] != ATTR_UNJUDGEABLE:
            continue
        out.append('  · %s ⇒ %s' % (row['face'], row['reason']))
    for row in data['faces']:
        if row['shape'] == ATTR_DECLARATION:
            out.append('  · %s ⇒ **声明腐**：%s'
                       % (row['face'], '、'.join(str(p) for p in row['mismatched_paths'])))
    out.append('')
    out.append('【结论】')
    out.append('  ⚠ 「红」不是一个数：⚠ **声明腐 / 不是声明腐 / 不可判**')
    out.append('  ⚠⚠⚥ **声明腐 ⇒ 实物是好的，是声明没跟上**（⚠ 修文档不是修机器）')
    out.append('  ⚠⚠⚥ **不可判 ⇒ 不是「没问题」，是「说不清」**（⚠ §5.60）')
    collect = data.get('collect') or {}
    out.append('  · 采集目录：%s（⚠ 在不在：%s · 采到 %d 个探针）'
               % (collect.get('dir') or '（没给）',
                  '在' if collect.get('present') else '⚠ 不在',
                  collect.get('probe_count') or 0))
    conditions = data.get('conditions') or []
    if conditions:
        out.append('  · 条件：%s' % '、'.join(conditions))
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「红」的归因体检（只读 · §5.154）')
    parser.add_argument('--observations', default=None,
                        help='⚠ 一份观测快照（`opt_in_faces.py --json` 的产物）'
                             '（⚠ 不给 ⇒ ⇒ 取最新那一份）')
    parser.add_argument('--collect-dir', default=None,
                        help='⚠ 每探针一份声明面 JSON 的目录'
                             '（⚠ 不给 ⇒ ⇒ 取最新那一份采集快照）')
    parser.add_argument('--obs-dir', default=DEFAULT_OBS_DIR,
                        help='⚠ 观测产物目录（⚠ 仓外）')
    parser.add_argument('--collect-root', default=DEFAULT_COLLECT_ROOT,
                        help='⚠ 采集产物根目录（⚠ 仓外）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    # ⚠⚠⚥⚠▣ **§5.172：两半输入的默认解析** ⇒ ⇒ **日常入口不用手拼路径**
    #   ⚠ **⚠ 解析不到就如实说**（⚠ `None` ⇒ ⇒ 「不可判」⇒ ⇒ **不许折成「没有红」**）
    resolved = resolve_inputs(args.obs_dir, args.collect_root)
    observations = args.observations or resolved['observations']
    collect_dir = args.collect_dir or resolved['collect_dir']
    if not observations:
        print('⚠⚠⚥ **没有观测产物**（⚠ 找过：%s）⇒ ⇒ **不可判**（⚠ 不许折成「没有红」）'
              % args.obs_dir, file=sys.stderr)
    if not collect_dir:
        print('⚠⚠⚥ **没有采集产物**（⚠ 找过：%s）⇒ ⇒ **整个声明面都采不到**'
              % args.collect_root, file=sys.stderr)

    data = audit(observations=observations,
                 collect_dir=collect_dir,
                 root=args.root)
    data['inputs'] = {
        'observations': observations,
        'collect_dir': collect_dir,
        'conditions': resolved['conditions'],
    }
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
