#!/usr/bin/env python3
"""**「回执报的那个『变了』，能不能当趋势看」** —— §5.173

⚠⚠⚥⚠▣ **⚠ 这一波在补什么** ——
⚠ §5.169 造了回执（`scripts/readings_receipt_audit.py`）⇒ ⇒ ⚠ **它每天都被跑**
⚠   （⚠ `daily_readings.py` 写完包就调它 ⇒ ⇒ ⚠ 回执是**包级字段**）
⚠ ⇒ ⇒ ⚠ 但 **§5.170 立的那句「那个数≈恒真」** ⚠ **在真机上又成立了**

⚠⚠⚥⚠▣ **⚠ 真机实测（§5.173 · `measured_from 2026-11-02T13:01:34Z`）** ——
⚠ **mini 与 MBP 同一天、同一个数「变了 33/35」** ⇒ ⇒ **成因完全相反**：
⚠ - ⚠ **mini**：33 = **10 条真变化 ＋ 23 条只因 `provenance.python_version_raw`**
⚠   （⚠ 解释器从 3.13.18 换到了 3.15.2 ⇒ ⇒ **那是【环境变了】、不是【读数变了】**）
⚠ - ⚠ **MBP**：33 = **5 条真变化 ＋ 28 条只因钟走了**（⚠ `measured_from` 等 ⇒ ⇒ 已被正确剥掉）
⚠ ⇒ ⇒ ⚠ **⇒ 那个数连「变了」这件事本身都分不清** ⇒ ⇒ **⇒ 它不是读数，是恒真**

⚠⚠⚥⚠▣ **⚠ 而根因不在回执的算式，在【真源与消费者的约定脱节】** ——
⚠ `scripts/_provenance.py` 白纸黑字写着 `python_version_raw`
⚠   「**必然**随解释器变 ⇒ **只许审计，不许当身份**」
⚠ ⇒ ⇒ ⚠ 而回执原先手抄了一份**自己的**易变字段表 ⇒ ⇒ **漏了它**
⚠ ⇒ ⇒ ⚠ **⇒ 真源改了，消费者不会知道** ⇒ ⇒ **⇒ 这就是「抄一份」的下场**

⚠⚠⚥⚠▣ **⚠ 本脚本答的是一个问题**：**「回执这次报的『变了』，能不能当趋势看」**
⚠ **四面**（⚠ 每面各自报结论 ⇒ ⇒ **不许折**）：
⚠ ① **信号面** —— ⚠ 「真变了 / 钟走了 / 出处变了 / 整包口径」各多少 ⇒ ⇒ **噪声占比**
⚠ ② **漏登记面** —— ⚠ 「真变化」里混进了**本该易变或本该是出处**的字段 ⇒ ⇒ **逐条点名**
⚠ ③ **环境面** —— ⚠ 两份包是**在什么环境下**产的 ⇒ ⇒ **换环境 ≠ 换结论**
⚠ ④ **理由面** —— ⚠ 回执说「不可比」的那些理由 ⇒ ⇒ **有没有其实是【没带身份】的**

⚠⚠⚥⚠▣ **⚠ §5.173 同时把【回执】治了**（⚠ 不然这个判据只是在旁边指指点点）：
⚠ - ⚠ **易变面 / 出处面搬进真源**（⚠ `_provenance.py` ⇒ ⇒ 唯一真源 ⇒ ⇒ 不许抄）
⚠ - ⚠ **回执新增两态**：`environment_only`（只因出处变了）· `UNIDENTIFIED`（没带身份）
⚠ - ⚠ **回执新增「内容摘要」**（⚠ 剥钟＋剥出处 ⇒ ⇒ 那才是「真变了」）
⚠ - ⚠ **回执的尺子补牙**（⚠ `_raw` 后缀 ⇒ ⇒ 仓里早就有那个约定）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试

用法：
    python3 scripts/readings_trend_audit.py
    python3 scripts/readings_trend_audit.py --json
    python3 scripts/readings_trend_audit.py --dir ~/some/dir
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
import daily_readings  # noqa: E402  —— 目录的唯一真源（⚠ 一个字节都不复制）
import readings_receipt_audit as rra  # noqa: E402  —— 回执的唯一真源（⚠ 不许重算一遍）

#: ⚠ **读数包目录的默认位置**（⚠ 从 `daily_readings` 引 ⇒ ⇒ 一个字节都不复制）
DEFAULT_DIR = daily_readings.DEFAULT_OUT_DIR

#: ⚠⚠⚥⚠▣ **⚠ 仓级约定：「`_raw` 后缀 = 原值、只许审计不许当身份」** ——
#: ⚠ **依据**：`tests/test_portability_contract.py`（「只认**明确标成 raw** 的键」）
#:   ＋ `scripts/_provenance.py` 的文档（「`python_version_raw` 带 `_raw` 后缀是刻意的」）
#: ⚠ ⇒ ⇒ **⇒ 一个 `_raw` 键出现在【真变化】里 ⇒ ⇒ 它违反了这条约定 ⇒ ⇒ 就是漏登记**
#: ⚠ ⚠⚠⚥ **⚠ 这不是「真源登记」的差集**（⚠ 消费者与真源共用一张表 ⇒ ⇒ 差集恒空 ⇒ ⇒ 那一面就废了）
#: ⇒ ⇒ **⇒ 所以漏登记必须相对于【仓级约定】来判** ⇒ ⇒ **⇒ 那一面才真的能测出漂移**
RAW_SUFFIX = '_raw'

#: ⚠ **总体状态：回执的状态（原样继承）**（⚠ 上游不可判 ⇒ ⇒ 下游不可判）
#: ⚠ **信任状态：这一轮能不能当趋势看**（⚠ 正交于状态 ⇒ ⇒ 两个维度各自不许折）
TRUSTED = 'TRUSTED'
NOISY = 'NOISY'
NOT_APPLICABLE = 'NOT_APPLICABLE'


def _bundle_provenance(bundle):
    return (bundle or {}).get('provenance') or {}


def _raw_paths(changed_paths):
    """⚠⚠⚥ **⚠ 哪些路径【按仓级约定】本该是易变 / 出处**（⚠ `_raw` 后缀）。

    ⚠ **为什么用形状而不是登记差集**：⚠ 消费者与真源共用一张表 ⇒ ⇒ 差集恒空
    ⇒ ⇒ **⇒ 那一面就永远测不出漂移** ⇒ ⇒ **⇒ 必须相对于【仓级约定】来判**
    """
    out = []
    for path in changed_paths or []:
        leaf = str(path).split('.')[-1].replace('[]', '')
        if leaf.endswith(RAW_SUFFIX):
            out.append(path)
    return out


def signal_face(receipt):
    """⚠ **① 信号面** —— ⚠ 「真变了 / 钟走了 / 出处变了 / 整包口径」各多少。

    ⚠ **⚠ 那个≈恒真的数**：⚠ 整包口径（`payload_changed`）**含钟走了**
    ⇒ ⇒ **⇒ 它永远接近全量** ⇒ ⇒ **⇒ 它不许当趋势看**（⚠ §5.170 的教训）
    """
    rows = receipt.get('entries') or []
    signal = len([r for r in rows if r.get('content_changed')])
    clock = len([r for r in rows if r.get('volatile_only')])
    environment = len([r for r in rows if r.get('environment_only')])
    whole = len([r for r in rows if r.get('payload_changed')])
    self_ref = len([r for r in rows if r.get('self_referential')])
    noise = clock + environment
    return {
        'compared': len(rows),
        'content_changed': signal,
        'clock_only': clock,
        'environment_only': environment,
        'whole_payload_changed': whole,
        'self_referential': self_ref,
        'noise': noise,
        'noise_ratio': (round(noise / whole, 4) if whole else None),
        'note': ('⚠ 整包口径 %s 条里只有 %s 条是【真变了】⇒ ⇒ '
                 '**那个数≈恒真**（⚠ 差 %s 条是钟走了或环境变了）'
                 % (whole, signal, noise)),
    }


def registration_face(receipt):
    """⚠ **② 漏登记面** —— ⚠ 「真变化」里混进了本该易变 / 该是出处的字段。

    ⚠ **⚠ 空 = 干净**：⚠ 没有 `_raw` 键混在「真变化」里
    ⇒ ⇒ **⇒ 说明易变面 / 出处面的登记跟得上真源**
    """
    suspects = []
    for row in receipt.get('entries') or []:
        if not row.get('content_changed'):
            continue
        for path in _raw_paths(row.get('changed_paths')):
            suspects.append({'name': row.get('name'), 'path': path})
    return {
        'unregistered_raw': suspects,
        'count': len(suspects),
        'note': ('⚠ 没有 `_raw` 键混在【真变化】里 ⇒ ⇒ 登记跟得上真源'
                 if not suspects else
                 '⚠⚠⚥ 有 %s 处 `_raw` 键被算成了【真变化】⇒ ⇒ **漏登记**'
                 % len(suspects)),
    }


def environment_face(receipt):
    """⚠ **③ 环境面** —— ⚠ 两份包是【在什么环境下】产的。

    ⚠ **换环境 ≠ 换结论** ⇒ ⇒ **⇒ 但比较必须带这个前提**（⚠ 不许剥了就忘）

    ⚠⚠⚥ **⚠ 两个粒度都要看**（⚠ 真机实测踩到过）——
    ⚠ **包级**：⚠ 整份包是哪个解释器产的（⚠ `provenance.python_version_raw`）
    ⚠ **条目级**：⚠ 有几条读数只因出处变了（⚠ `environment_only`）
    ⚠ ⇒ ⇒ **⇒ 只看包级会漏掉条目级** ⇒ ⇒ **⇒ 而那正是那 22 条假变化的来源**
    """
    env = receipt.get('environment') or {}
    rows = receipt.get('entries') or []
    entry_changed = len([r for r in rows if r.get('environment_only')])
    bundle_changed = bool(env.get('changed'))
    return {
        'earlier_python_version': env.get('earlier_python_version'),
        'later_python_version': env.get('later_python_version'),
        'bundle_changed': bundle_changed,
        'entry_environment_changed': entry_changed,
        'changed': bool(bundle_changed or entry_changed),
        'note': env.get('note'),
    }


def reasons_face(receipt, out_dir=DEFAULT_DIR):
    """⚠ **④ 理由面** —— ⚠ 回执说「不可比」的那些理由 ⇒ ⇒ **有没有其实是【没带身份】的**。

    ⚠⚠⚥ **⚠ §5.173 抓到的第三个洞**：⚠ 「缺身份（不可判）」与「不是同一棵树（不可比）」
    ⇒ ⇒ **两种不同的原因** ⇒ ⇒ **⇒ 折进同一个状态 ⇒ ⇒ 理由就与事实不符了**
    ⚠ ⇒ ⇒ **真机实测**：⚠ 11-01 14:28 那轮回执报 `INCOMPARABLE`
    ⇒ ⇒ **而它跳过的 6 份其实都是同一台机、同一棵树 —— 只是旧版格式没带 `tree_root`**
    """
    state = receipt.get('state')
    misreported = []
    for row in receipt.get('skipped') or []:
        reason = str(row.get('reason') or '')
        # ⚠⚠⚥ **⚠ 只抓「把缺口说成事实」的那一种** ⇒ ⇒ 理由里说的是【没带身份】
        if '没带身份' not in reason and '没带机器身份' not in reason:
            continue
        # ⚠⚠⚥ **⚠ 回执自己报的是【没带身份】时 ⇒ ⇒ 那是诚实的 ⇒ ⇒ 不算错**
        if state != rra.INCOMPARABLE:
            continue
        misreported.append({'path': row.get('path'), 'reason': reason})
    return {
        'receipt_state': state,
        'skipped_count': len(receipt.get('skipped') or []),
        'misreported_as_incomparable': misreported,
        'count': len(misreported),
        'note': ('⚠ 回执把【没带身份】说成了【不可比】⇒ ⇒ **理由与事实不符**'
                 if misreported else
                 '⚠ 回执的不可比理由与事实相符（⚠ 缺身份的那份它报的是【没带身份】）'),
    }


def audit(out_dir=DEFAULT_DIR):
    """⚠ **判据**（⚠ 只读 ⇒ ⇒ 不写、不剪、不改任何东西）。"""
    base = {
        'tool': 'readings_trend_audit',
        'provenance': provenance(),
        'dir': str(Path(os.path.expanduser(out_dir))),
        'state': rra.UNJUDGEABLE,
        'trust': NOT_APPLICABLE,
        'receipt_state': None,
        'earlier': None,
        'later': None,
        'faces': {},
        'notes': [],
        'note': None,
    }

    receipt = rra.audit(out_dir=out_dir)
    base['receipt_state'] = receipt.get('state')
    base['earlier'] = receipt.get('earlier')
    base['later'] = receipt.get('later')
    base['state'] = receipt.get('state') or rra.UNJUDGEABLE
    base['notes'] = list(receipt.get('skipped') or [])

    if base['state'] != rra.COMPARED:
        # ⚠⚠⚥ **⚠ 上游不可判 ⇒ ⇒ 下游不可判**（⚠ 不许自己另起一套结论）
        base['note'] = ('⚠ 回执这一轮是【%s】⇒ ⇒ **本判据不可判**（⚠ 不可判 ≠ 没变）'
                        '（⚠ 理由见回执：%s）'
                        % (base['state'], receipt.get('note') or '—'))
        return base

    faces = {
        'signal': signal_face(receipt),
        'registration': registration_face(receipt),
        'environment': environment_face(receipt),
        'reasons': reasons_face(receipt, out_dir=out_dir),
    }
    base['faces'] = faces

    # ⚠⚠⚥ **⚠ 总裁决**（⚠ 四面 ⇒ ⇒ 只要有一面脏 ⇒ ⇒ 就是 `NOISY` ⇒ ⇒ 逐条点名）
    dirty = []
    if faces['registration']['count']:
        dirty.append('漏登记面：%s 处 `_raw` 键被算成了【真变化】'
                     % faces['registration']['count'])
    if faces['environment']['changed']:
        dirty.append('环境面：解释器从 `%s` 换到了 `%s`'
                     % (faces['environment']['earlier_python_version'],
                        faces['environment']['later_python_version']))
    if faces['reasons']['count']:
        dirty.append('理由面：%s 处【没带身份】被说成了【不可比】'
                     % faces['reasons']['count'])
    if faces['signal']['noise'] and not faces['signal']['content_changed']:
        dirty.append('信号面：这一轮【一条真变化都没有】、全是噪声')
    if dirty:
        base['trust'] = NOISY
        base['note'] = '⚠ 这一轮的『变了』**不能直接当趋势看**（⚠ 逐条点名）：%s' % '；'.join(dirty)
    else:
        base['trust'] = TRUSTED
        base['note'] = ('⚠ 信号面、漏登记面、环境面、理由面**四面都干净**'
                        '⇒ ⇒ **这一轮的『变了』可以当趋势看**')
    return base


def render(data):
    """⚠ **人看的摘要**（⚠ 四面分开报 · ⚠ 状态与信任分开报）。"""
    prov = data.get('provenance') or {}
    lines = ['「回执报的『变了』能不能当趋势看」（只读 · §5.173）']
    lines.append('出处：measured_from=%s · machine_id=%s · machine_node=%s'
                 % (prov.get('measured_from'), prov.get('machine_id'),
                    prov.get('machine_node')))
    lines.append('状态：%s（⚠ 回执那一轮的状态）· 信任：%s'
                 % (data.get('state'), data.get('trust')))
    if data.get('note'):
        lines.append('   · %s' % data.get('note'))
    earlier = data.get('earlier') or {}
    later = data.get('later') or {}
    if later.get('path'):
        lines.append('新那一份：%s · %s' % (later.get('generated_at'), later.get('path')))
    if earlier.get('path'):
        lines.append('旧那一份：%s · %s' % (earlier.get('generated_at'), earlier.get('path')))
    faces = data.get('faces') or {}
    signal = faces.get('signal') or {}
    if signal:
        lines.append('① 信号面：比了 %s 条 · **真变了 %s** · 钟走了 %s · 出处变了 %s · 整包口径 %s'
                     % (signal.get('compared'), signal.get('content_changed'),
                        signal.get('clock_only'), signal.get('environment_only'),
                        signal.get('whole_payload_changed')))
        if signal.get('self_referential'):
            lines.append('   · ⚠ 其中 %s 条是【自指】（趋势体检自己 ⇒ ⇒ 它变是必然的）'
                         % signal.get('self_referential'))
    reg = faces.get('registration') or {}
    if reg:
        lines.append('② 漏登记面：%s' % reg.get('note'))
        for row in reg.get('unregistered_raw') or []:
            lines.append('   · %s · %s' % (row.get('name'), row.get('path')))
    env = faces.get('environment') or {}
    if env:
        lines.append('③ 环境面：解释器 %s → %s%s'
                     % (env.get('earlier_python_version'), env.get('later_python_version'),
                        '（⚠ 变了 ⇒ ⇒ 这轮比较带这个前提）' if env.get('changed') else ''))
    reasons = faces.get('reasons') or {}
    if reasons:
        lines.append('④ 理由面：%s' % reasons.get('note'))
        for row in reasons.get('misreported_as_incomparable') or []:
            lines.append('   · %s · %s' % (row.get('path'), row.get('reason')))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='回执的『变了』能不能当趋势看（只读 · §5.173）')
    parser.add_argument('--dir', default=DEFAULT_DIR, help='读数包目录')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(out_dir=args.dir)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
