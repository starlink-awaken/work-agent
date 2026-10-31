#!/usr/bin/env python3
"""**「声明面准入」的体检** —— 声明面只收【不该自己变】的量（只读 · §5.157）

⚠⚠⚥⚠⚣ **主题**（⚠ §5.155 / §5.156 实测之后）——
⚠ **「会自己长」的量写成等值声明 ⇒ ⇒ 每写一次就腐一次** ⇒ ⇒ **反复腐 ⇒ 没人信它**
⚠ ⇒ ⇒ **而「缩水」（实测 < 下限）是真的事故** ⇒ ⇒ **所以它不许被一起丢掉**
⚠ ⇒ ⇒ ✅ **所以它有自己的声明形态**：〔机检 `路径≥N`〕（⚠ **下限**）
⚠ ⇒ ⇒ **只增时不红 · 缩水才红**

⚠⚠⚥⚠⚣⚠⚥ **为什么还要一份【准入册】**（⚠ §5.157 实测）——
⚠ ⚠ **「两次读相同」不足以当准入判据**：⚠ **mini 两遍读（间隔 25 分钟）44/44 全不变**
⚠ ⚠ ⇒ ⇒ **而 `card_records.history_rows` 家族是在【4.5 小时后】才动的**（§5.156）
⚠ ⚠ ⇒ ⇒ **短窗口看不见 ⇒ ⇒ 「两次读不变」会把它放回等值声明 ⇒ ⇒ 又一次腐**
⚠ ⚠ ⇒ ⇒ ✅ **所以准入靠【这个量是不是累计量】（形态），两次读只当【辅证】**
⚠ ⚠ ⇒ ⇒ ⚠ **而形态是【判据】⇒ ⇒ 它得落成一份【可机检的册子】**

⚠ **本册子的四件事**（⚠ 纯函数 · 只读 · 非探针 · 不加判红面 ⇒ ⇒ **门禁面仍 41**）：
⚠ ① **未准入**：声明面里出现了册子外的路径 ⇒ ⇒ **绕过准入**
⚠ ② **形态不符**：册子说它是下限、文档写的是等值（**或反过来**）⇒ ⇒ **形态被偷换**
⚠ ③ **形态与语义对不上**（⚠ **§5.158 新增**）：册子里的【语义分类】与【形态】矛盾
⚠    ⇒ ⇒ **下限只许给「增长是常态」的量**（累计事件 / 只增库）
⚠    ⇒ ⇒ **等值只许给「增删都正常」的量**（补集余数 / 覆盖率满足度 / 存在量状态）
⚠    ⇒ ⇒ ⚠ **册子没写分类 ⇒ 不可判 ⇒ ⇒ 不许折成「合规」**
⚠ ④ **已退出**：册子里有、声明面里没有 ⇒ ⇒ **只报不判红**（⚠ 退出是正常动作）
⚠ ⑤ **同伴缺失 / 不同族**（⚠ **§5.159 新增**）：每个存量类读数都要带一个
⚠    **【可并排看的同伴】**（⚠ 同族的另一个读数）⇒ ⇒ **并排看才能分出
⚠    「真丢了 / 被搬走了 / 只是变成链接了」** ⇒ ⇒ ⚠ **没有同伴 ⇒ 明说没有**
⚠    （`null`）⇒ ⇒ ⚠ **不许缺项**（缺项 = 决策没做 ⇒ ⇒ 判红）

⚠ **CI 上的真闸是合同测试**（⚠ 本脚本只产读数、不判红 —— ⚠ 遵守「不再加门禁」）

用法：
    python3 scripts/declaration_admission.py --json
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from _declared_vs_measured import (  # noqa: E402 —— 声明面解析引它，不复制
    EQUAL_KIND, FLOOR_KIND, UNDECIDABLE_VALUE,
    parse_declared_claims, plan_declaration_zone)
from _provenance import provenance  # noqa: E402 —— 读数的出处唯一真源

#: ⚠⚠⚥⚠▣ **§5.158：语义分类**（⚠ 形态不只是「等值 / 下限」⇒ ⇒ 还要说清【为什么】）
#:   ⚠ **下限 ⇒ 语义必须是「增长是常态」**（累计事件 / 只增库）
#:   ⚠ **等值 ⇒ 语义必须是「增删都正常」**（补集余数 / 覆盖率满足度 / 存在量状态）
FLOOR_CLASSES = ('累计事件', '只增库')
EQUAL_CLASSES = ('补集余数', '覆盖率满足度', '存在量状态')

#: ⚠ **准入册在仓里的位置**（⚠ 相对路径分段 ⇒ ⇒ **不是 Python 源文件路径字面量**）
ADMISSION_REL = os.path.join('docs', 'DECLARATION-ADMISSION.json')
__all__ = ['ADMISSION_REL', 'load_admission', 'check_admission',
           'render', 'default_plan_path']


def default_plan_path():
    """⚠ **方案文档在仓里的位置**（⚠ 引判据层那份，不复制）。"""
    from _declared_vs_measured import default_plan_path as _p
    return _p()


def load_admission(root):
    """⚠ **读准入册** ⇒ ⇒ **读不到 ⇒ `(None, 原因)`**（⚠ 读不到 ≠ 空 ≠ 没有漏项）。"""
    path = os.path.join(root, ADMISSION_REL)
    try:
        with io.open(path, encoding='utf-8') as fh:
            return json.load(fh), None
    except (OSError, ValueError) as exc:
        return None, '%s: %s' % (type(exc).__name__, exc)


def check_admission(plan_text, admission):
    """⚠ **声明面 vs 准入册** ⇒ ⇒ **纯函数**（§5.157）。

    ⚠⚠⚥⚠⚣ **三条判据**：
    ⚠ ① **未准入** —— 声明面里出现了册子外的路径 ⇒ ⇒ **绕过准入**
    ⚠ ② **形态不符** —— 册子说下限、文档写等值（**或反过来**）⇒ ⇒ **形态被偷换**
    ⚠ ③ **已退出** —— 册子里有、声明面里没有 ⇒ ⇒ **只报不判红**（⚠ 退出是正常动作）

    ⚠⚠⚥ **读不到册子 ⇒ ⇒ 不可判**（⚠ **不许折成「没有漏项」**）
    """
    out = {'verdict': 'UNKNOWN', 'detail': '', 'not_admitted': [],
           'kind_mismatch': [], 'class_mismatch': [], 'retired': [],
           'declared_paths': 0, 'floor_paths': 0, 'stable_paths': 0,
           'zones': [], 'class_counts': {}, 'companion_missing': [],
           'companion_mismatch': [], 'companion_state': 'UNKNOWN'}
    if not isinstance(admission, dict):
        out['verdict'] = 'UNREADABLE'
        out['detail'] = ('⚠ **读不到准入册** ⇒ ⇒ **不可判**'
                         '（⚠ 读不到 ≠ 没有漏项）')
        return out
    paths = admission.get('paths')
    if not isinstance(paths, dict) or not paths:
        out['verdict'] = 'UNREADABLE'
        out['detail'] = ('⚠ **准入册里没有路径表** ⇒ ⇒ **不可判**'
                         '（⚠ 空 ≠ 全都合规）')
        return out
    zone, zones = plan_declaration_zone(plan_text or '')
    out['zones'] = list(zones)
    decls = parse_declared_claims(zone)
    seen = {}
    for d in decls:
        p = d.get('path')
        # ⚠⚠⚥⚠⚣ **「不可判」不约束形态**（⚠ 它说的是【这台机读不到】⇒ ⇒ **不是等值主张**）
        #   ⚠ **而它【不是 0，也不是空】** ⇒ ⇒ **不许折成「等于某个数」**
        if d.get('value') == UNDECIDABLE_VALUE:
            continue
        kind = FLOOR_KIND if d.get('kind') == FLOOR_KIND else EQUAL_KIND
        seen.setdefault(p, set()).add(kind)
    out['declared_paths'] = len(seen)
    for p in sorted(seen):
        kinds = seen[p]
        entry = paths.get(p)
        if not isinstance(entry, dict):
            out['not_admitted'].append({'path': p, 'declared_kinds': sorted(kinds)})
            continue
        want = entry.get('kind')
        if want not in (EQUAL_KIND, FLOOR_KIND):
            out['kind_mismatch'].append({'path': p, 'declared_kinds': sorted(kinds),
                                         'admission': want})
            continue
        if want not in kinds:
            out['kind_mismatch'].append({'path': p, 'declared_kinds': sorted(kinds),
                                         'admission': want})
            continue
        # ⚠⚠⚥⚠▣ **§5.158：形态必须与语义分类对得上**（⚠ 形态不许被偷换）——
        #   ⚠ **下限 ⇒ 语义是「增长是常态」**（累计事件 / 只增库）
        #   ⚠ **等值 ⇒ 语义是「增删都正常」**（补集余数 / 覆盖率满足度 / 存在量状态）
        #   ⚠ **册子没写 class ⇒ 不可判 ⇒ ⇒ 不许折成「合规」**
        cls = entry.get('class')
        allowed = FLOOR_CLASSES if want == FLOOR_KIND else EQUAL_CLASSES
        if not isinstance(cls, str) or cls not in allowed:
            out['class_mismatch'].append({
                'path': p, 'admission': want, 'class': cls,
                'allowed': list(allowed),
                'detail': ('⚠ 册子里的语义分类与形态对不上'
                           if isinstance(cls, str)
                           else '⚠ 册子没写语义分类（⚠ 不可判 ≠ 合规）')})
    # ⚠⚠⚥⚠▣ **§5.159：同伴表**（⚠ 存量类读数必须带一个可并排看的同伴）——
    #   ⚠ **册子里没有同伴表 ⇒ ⇒ 不可判**（⚠ 不许折成「没有缺口」⇒ ⇒ 不判红）
    #   ⚠ **缺项 ⇒ 判红**（⚠ 缺项 = 这个读数的「变了我怎么知道」还没决定）
    #   ⚠ **同伴不同族 ⇒ 判红**（⚠ 不同族的读数并排看 ⇒ 看不出病因）
    companions = admission.get('companions')
    if isinstance(companions, dict):
        out['companion_state'] = 'READ'
        for p in sorted(paths):
            if p not in companions:
                out['companion_missing'].append(p)
                continue
            c = companions[p]
            if c is None:
                continue          # ⚠ **明说没有同伴**（⚠ 合法）
            if not isinstance(c, str) or not c:
                out['companion_mismatch'].append({'path': p, 'companion': c})
                continue
            fam = p.rsplit('.', 1)[0]
            cfam = c.rsplit('.', 1)[0]
            if fam != cfam:
                out['companion_mismatch'].append({'path': p, 'companion': c,
                                                  'family': fam,
                                                  'companion_family': cfam})
    else:
        out['companion_state'] = 'UNREADABLE'
    for p in sorted(paths):
        if p not in seen:
            out['retired'].append(p)
    for _p, _e in paths.items():
        if isinstance(_e, dict) and isinstance(_e.get('class'), str):
            out['class_counts'][_e['class']] = out['class_counts'].get(_e['class'], 0) + 1
    out['floor_paths'] = len([p for p, e in paths.items()
                              if isinstance(e, dict) and e.get('kind') == FLOOR_KIND])
    out['stable_paths'] = len([p for p, e in paths.items()
                               if isinstance(e, dict) and e.get('kind') == EQUAL_KIND])
    bad = bool(out['not_admitted'] or out['kind_mismatch']
               or out['class_mismatch'] or out['companion_missing']
               or out['companion_mismatch'])
    # ⚠⚠⚥⚠▣ **§5.159：册子里没有同伴表 ⇒ ⇒ 不可判**（⚠ 不许折成「没有缺口」）
    #   ⚠ **不可判不许折成「合规」** ⇒ ⇒ 判定不许是 CONSISTENT
    #   ⚠⚠⚥ **但真问题不许被「不可判」盖住** ⇒ ⇒ **先看有没有别的坏桶**
    unreadable = (out['companion_state'] != 'READ')
    out['verdict'] = 'DRIFTED' if bad else 'CONSISTENT'
    if bad:
        out['verdict'] = 'DRIFTED'
    elif unreadable:
        out['verdict'] = 'UNREADABLE'
        out['detail'] = ('⚠ **册子里没有同伴表** ⇒ ⇒ **不可判**'
                         '（⚠ 读不到 ≠ 没有缺口 ⇒ ⇒ 不许折成「合规」）')
    elif bad:
        out['detail'] = ('⚠ **声明面越过了准入册** ⇒ ⇒ 未准入 **%d** 条 · '
                         '形态不符 **%d** 条 · 形态与语义不符 **%d** 条 · '
                         '同伴缺项 **%d** 条 · 同伴不同族 **%d** 条 '
                         '⇒ ⇒ **准入规矩被绕过**'
                         % (len(out['not_admitted']), len(out['kind_mismatch']),
                            len(out['class_mismatch']),
                            len(out['companion_missing']),
                            len(out['companion_mismatch'])))
    else:
        out['detail'] = ('✅ **声明面 %d 条路径全部在册**（⚠ 下限 **%d** · '
                         '等值 **%d**）· 语义分类 **%d** 类（%s）· 已退出 **%d** 条'
                         '（⚠ 只报不判红）'
                         % (out['declared_paths'], out['floor_paths'],
                            out['stable_paths'], len(out['class_counts']),
                            '、'.join('%s %d' % (k, v)
                                      for k, v in sorted(out['class_counts'].items())),
                            len(out['retired'])))
    return out


def render(res):
    """⚠ **人看的版本**（⚠ 逐条点名 ⇒ ⇒ 不许只给一个数）。"""
    lines = ['声明面准入体检（只读 · §5.157 / §5.159）']
    if not isinstance(res, dict) or not res:
        return '\n'.join(lines)
    lines.append('  判定 **%s** · %s' % (res.get('verdict') or 'UNKNOWN',
                                         res.get('detail') or ''))
    for item in res.get('not_admitted') or []:
        lines.append('    ✗ **`%s`** 不在准入册里 ⇒ ⇒ **绕过准入**（声明形态 %s）'
                     % (item.get('path'), '、'.join(item.get('declared_kinds') or [])))
    for item in res.get('kind_mismatch') or []:
        lines.append('    ✗ **`%s`** 形态不符 ⇒ ⇒ 册子说 **%s** · 文档写 **%s**'
                     % (item.get('path'), item.get('admission'),
                        '、'.join(item.get('declared_kinds') or [])))
    for item in res.get('class_mismatch') or []:
        lines.append('    ✗ **`%s`** 形态与语义对不上 ⇒ ⇒ 册子写 **%s** / 分类 **%s**'
                     '（⚠ 这一形态只许：%s）'
                     % (item.get('path'), item.get('admission'),
                        item.get('class') or '（没写）',
                        '、'.join(item.get('allowed') or [])))
    for p in res.get('companion_missing') or []:
        lines.append('    ✗ **`%s`** 没有同伴 ⇒ ⇒ **存量读数变了怎么办没人定**'
                     '（⚠ 明说没有要写 `null`）' % p)
    for item in res.get('companion_mismatch') or []:
        lines.append('    ✗ **`%s`** 的同伴 **`%s`** 不同族 ⇒ ⇒ **并排看看不出病因**'
                     % (item.get('path'), item.get('companion')))
    if res.get('companion_state') == 'UNREADABLE':
        lines.append('    · ⚠ **册子里没有同伴表** ⇒ ⇒ **不可判**（⚠ 不许折成「没有缺口」）')
    for p in res.get('retired') or []:
        lines.append('    · `%s` 已退出声明面（⚠ 只报不判红）' % p)
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='「声明面准入」体检（只读 · §5.157）')
    ap.add_argument('--root', default=str(ROOT))
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args(argv)

    admission, err = load_admission(args.root)
    plan_path = default_plan_path()
    try:
        with io.open(plan_path, encoding='utf-8') as fh:
            plan_text = fh.read()
    except OSError as exc:
        plan_text = ''
        err = err or ('%s: %s' % (type(exc).__name__, exc))
    res = check_admission(plan_text, admission)
    if err and res.get('verdict') == 'CONSISTENT':
        res['verdict'] = 'UNREADABLE'
        res['detail'] = ('⚠ **读不到准入册**（%s）⇒ ⇒ **不可判**'
                         '（⚠ 读不到 ≠ 没有漏项）' % err)
    res['provenance'] = provenance()
    res['provenance']['tool'] = 'declaration_admission'
    res['provenance']['mode'] = 'offline'
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(res))
    return 0


if __name__ == '__main__':
    sys.exit(main())
