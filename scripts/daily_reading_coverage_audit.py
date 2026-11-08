#!/usr/bin/env python3
"""**「日常入口的覆盖面」体检** —— 清单是手写的 ⇒ ⇒ 而它已经和实物对不上了（只读 · §5.168）

⚠⚠⚥⚠▣ **这一波问的是「§5.164 那句『把 29 条只读体检各跑一遍』还成立吗」** ——
⚠ §5.164 造了日常入口 `scripts/daily_readings.py` ⇒ ⇒ 它的清单 `AUDIT_REGISTRY`
⚠ **是手写的 29 条** ⇒ ⇒ 而**实物在长** ⇒ ⇒ ⚠ **没人核过这两边还对不对得上**
⚠ ⇒ ⇒ ⚠ **而且没人能说出「差的那些」是【故意排除】还是【忘了】** ⇒ ⇒ ⇒ **那个差是【不可判】**
⚠ ⇒ ⇒ ⚠ **而同一份仓里就坐着答案** —— ⚠ `declaration_drift_sweep.py`
⚠ **的清单是从实物推导的**（⚠ §5.108：「清单从实物推导 ⇒ ⇒ 不可能腐」）
⚠ ⇒ ⇒ ⚠ **两个清单，一个从实物推导、一个手写 ⇒ ⇒ 后者迟早腐** ⇒ ⇒ **本波把它变成【可核】的**

⚠⚠⚥⚠▣ **⚠ 实测（`measured_from 2026-11-01` · 机器 `Mac-mini`）——
⚠ **候选 33 条（`scripts/*_audit.py` ＋ 显式额外项）· 清单 29 条 ⇒ ⇒ 4 条候选【一个都没被认领】**
⚠ ⇒ ⇒ ⚠ **而那 4 条里有 2 条直接就能跑（只读 ＋ `--json`）· 1 条有只读模式（`--no-write`）**
⚠ ⇒ ⇒ ⚠ **1 条与清单里已有的 `declaration_stability_audit` 同型（要两份观测产物 ⇒ ⇒ 该记「跳过 ＋ 原因」）**
⚠ ⇒ ⇒ ⚠⚠⚥ **形状面还有一处更隐蔽的腐**：⚠ **清单里 29 条没有一条带 `--json`**
⚠ ⇒ ⇒ ⚠ **⇒ ⇒ 「调到了」≠「读到了」⇒ ⇒ 包里每一条的 `payload` 都是 `null`**
⚠ ⇒ ⇒ ⚠ **⇒ ⇒ 而「有读数 28」那个数只是「退出码是 0」**（⚠ §5.164 自己写的四态里没有这一位）

⚠⚠⚥⚠▣ **两个面，各管一件事（⚠ 不许折成一个数）**——
| 面 | 问的是 | 状态 |
|---|---|---|
| **① 成员面** | 候选集里每一个都被清单认领了吗 | `COVERED` / `COVERED_SKIPPED` / `MISSING` |
| **② 形状面** | 被认领的那些，**读数真的落进包里了吗** | `captures_reading`（⚠ 请求了机读输出吗）|

⚠⚠⚥ **四态不许折**（⚠ 仓里的老规矩）——
⚠ `COVERED` —— 候选 ＋ 在清单里 ＋ 会跑
⚠ `COVERED_SKIPPED` —— 候选 ＋ 在清单里 ＋ **已登记本次不跑**（⚠ **原因必须写出来** ⇒ ⇒ 空原因不算认领）
⚠ `MISSING` —— 候选 ＋ **不在清单里** ⇒ ⇒ **洞**（⚠ 故意排除还是忘了 ⇒ ⇒ 本判据**分不出来** ⇒ ⇒ 只点名）
⚠ `OUT_OF_RULE` —— 在清单里 ＋ **候选规则没覆盖它** ⇒ ⇒ **规则的盲区**（⚠ 逐条点名 ⇒ ⇒ 边界不许是隐式的）
⚠ `EXTRA` —— 在清单里 ＋ **指向的文件不存在** ⇒ ⇒ **陈旧条目**

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **清单不许复制**（⚠ `AUDIT_REGISTRY` 从 `daily_readings` 引 ⇒ ⇒ **一个字节都不另写一份**）

用法：
    python3 scripts/daily_reading_coverage_audit.py
    python3 scripts/daily_reading_coverage_audit.py --json
"""
from __future__ import annotations

import argparse
import fnmatch
import glob
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

#: ⚠⚠⚥ **候选规则（⚠ 声明面）** —— ⚠ **哪些脚本算「只读体检」**
#:
#: ⚠ **规则 1：仓里的命名约定** —— ⚠ §5.164 自己就是这么定义体检的
#:   （⚠ 「仓里有一大批**只产读数、不判红的体检**（`scripts/*_audit.py`）」）
#: ⇒ ⇒ ⚠ **所以这条规则不是本判据发明的** ⇒ ⇒ 它是**既有声明**
CANDIDATE_GLOBS = ('scripts/*_audit.py',)

#: ⚠⚠⚥ **探针那一族**（⚠ **不进候选集** —— ⚠ 探针归 `declaration_drift_sweep.py` 那一层
#: ⇒ ⇒ ⚠ **探针数仍 13**）
PROBE_GLOBS = ('scripts/*_probe.py',)

#: ⚠⚠⚥ **私有实现那一族**（⚠ `scripts/_*.py` ⇒ ⇒ **模块**，不是体检）
HELPER_GLOBS = ('scripts/_*.py',)

#: ⚠⚠⚥⚠▣ **⚠ 子目录那一族**（⚠ §5.169）——
#: ⚠ **日常入口调的是【平铺的】`scripts/*.py`** ⇒ ⇒ ⚠ **子目录里的 .py 不是候选**
#: ⇒ ⇒ ⚠ **但它们也不是「没人判」** ⇒ ⇒ ⚠ **它们归【子包/子项目】那一层**
#: ⇒ ⇒ ⚠ **⚠ 有一条例外**：⚠ **名字像体检的（`*_audit.py`）不许被这条规则吃掉**
#: ⇒ ⇒ ⚠ **⇒ ⇒ 那种要【显式登记】**（⚠ 否则「名字像体检却没人管」这件事就看不见了）
SUBDIR = 'SUBDIR'

#: ⚠ **「名字像体检」的那条命名约定**（⚠ 仓顶层用它选候选 ⇒ ⇒ 子目录里也得认它）
CANDIDATE_NAME_SUFFIX = '_audit.py'

#: ⚠⚠⚥ **候选规则 2：显式声明的额外候选**（⚠ 逐条写明「为什么它是体检」）
#:
#: ⚠⚠⚥⚠▣ **⚠ 为什么要有这一条** —— ⚠ **文件名只是【命名约定】⇒ ⇒ 它天生有盲区**
#: ⇒ ⇒ ⚠ **仓里已经存在反例**（⚠ `declaration_admission.py` ⇒ ⇒ 它在清单里，
#: ⇒ ⇒ ⚠ **只是因为有人记得才进去的**）⇒ ⇒ ⚠ **靠命名兜底 ⇒ ⇒ 迟早漏**
DECLARED_EXTRA_CANDIDATES = (
    ('scripts/declaration_admission.py',
     '⚠ §5.157 立的那条只读判据 ⇒ ⇒ 它就是一条体检 ⇒ ⇒ 只是名字不叫 `_audit.py`'),
    ('scripts/section_number_registry.py',
     '⚠ §5.134 立的那条只读判据（「号归属台账」）⇒ ⇒ 它就是一条体检 ⇒ ⇒ 只是名字不叫 `_audit.py`'),
    ('scripts/studio_facts_collect.py',
     '⚠ §5.178 立的那条**只读事实采集器**（⚠ 两台 studio 的身份/监听/监管/三仓 HEAD）'
     '⇒ ⇒ 它只产读数、不判红 ⇒ ⇒ 它就是一条体检 ⇒ ⇒ 只是名字不叫 `_audit.py`'
     '（⚠ ⚠ 它【只读远端】⇒ ⇒ 远端一个字都不改）'),
)

#: ⚠⚠⚥ **⚠ 显式声明的【射程外】脚本**（⚠ §5.149 的射程登记同族 —— ⚠ 逐条写明理由）
#:
#: ⚠⚠⚥⚠▣ **⚠ 为什么必须有这张表** —— ⚠ **「没被认领」与「被明确排除」是两件事**
#: ⇒ ⇒ ⚠ **没有这张表 ⇒ ⇒ 差是不可判的**（⚠ 分不出「故意排除」还是「忘了」）
#: ⇒ ⇒ ⚠ **⇒ ⇒ 有了这张表 ⇒ ⇒ 每个脚本都有明确归属 ⇒ ⇒ 差就【可判】了**
DECLARED_NON_CANDIDATES = (
    ('scripts/acceptance_catalog.py',
     '⚠ 设计期工具（追溯候选 test 引用）⇒ ⇒ 不产日常读数 ⇒ ⇒ 且它会写索引'),
    ('scripts/cards_prune_orphans.py',
     '⚠⚠⚥ **它是【动作】**（删孤儿卡片）⇒ ⇒ **不许进只读层**'),
    ('scripts/daily_readings.py',
     '⚠ **它就是被审的那个跑器** ⇒ ⇒ 不能自己审自己'),
    ('scripts/declaration_drift_sweep.py',
     '⚠ 它收的是**探针** ⇒ ⇒ §5.164 硬边界 ③（清单里不许有探针）'
     '；⚠ §5.172：它现在还是【采集器】（⚠ 落一份采集快照到仓外）'
     '⇒ ⇒ **采集器与只读层是两层**（⚠ 同 `opt_in_faces.py`）'),
    ('scripts/fleet_observe.py',
     '⚠ 它是**采集器**（会写采集产物）⇒ ⇒ 不是「只产读数」那一层'),
    ('scripts/kems_reflux_accept.py',
     '⚠⚠⚥ **它是【动作】**（接纳回流候选）⇒ ⇒ **不许进只读层**'),
    ('scripts/kems_reflux_candidates.py',
     '⚠ 它是 kems 链的一环（产出周审清单 md）⇒ ⇒ 有人裁决那一族'),
    ('scripts/kems_reflux_common.py',
     '⚠ 它是 kems 链的**共享实现**（模块）⇒ ⇒ 不是体检'),
    ('scripts/memory_secret_scan.py',
     '⚠⚠⚥ **它输出【密钥指纹】** ⇒ ⇒ **不许落进每天一份的包里**（⚠ 那是密钥暴露面那一层）'),
    ('scripts/mutation_harness.py',
     '⚠ 开发期工具（变异尺子）⇒ ⇒ 不产日常读数'),
    ('scripts/ops_digest.py',
     '⚠ 它生成私有新报告（会写）⇒ ⇒ 不是「只产读数」那一层'),
    ('scripts/opt_in_faces.py',
     '⚠ 它跑 **41 个 opt-in 门禁面** ⇒ ⇒ 会判红 ⇒ ⇒ 不是「只产读数」那一层'
     '；⚠ §5.171：它现在还是【采集器】（⚠ 落一份观测产物到仓外）'
     '⇒ ⇒ **采集器与只读层是两层**（⚠ 同 `fleet_observe.py`）'),
    ('scripts/project_check.py',
     '⚠ 开发期工具（计划与源码自检）⇒ ⇒ 不产日常读数'),
    ('scripts/rehearse_card_migration.py',
     '⚠⚠⚥ **它是【演练】**（⚠ 会执行被检查的代码）⇒ ⇒ **不许进只读层**'),
    ('scripts/reports_catalog.py',
     '⚠ 它扫资料、刷新时写索引 ⇒ ⇒ 不是「只产读数」那一层'),
    ('scripts/readings_receipt_audit.py',
     '⚠⚠⚥ **它是那份包的【回执】、不是那本包的一条** ⇒ ⇒ ⇒ 不进清单（⚠ 否则它与自己比）'),
    ('scripts/sched_health_check.py',
     '⚠ 它的回执是**推送**（Bark）不是读数 ⇒ ⇒ 且它没有机读输出'),
    ('scripts/secret_rotation_checklist.py',
     '⚠⚠⚥ **它要扫描器的 JSON 作输入** ⇒ ⇒ **日常入口表达不了这个依赖** ⇒ ⇒ 不进这一层'),
    ('scripts/weekly_adjudication_check.py',
     '⚠ 它的回执是**推送**（Bark）不是读数 ⇒ ⇒ 且它没有机读输出'),
)

#: ⚠⚠⚥ **六态**（⚠ 不许折）
COVERED = 'COVERED'
COVERED_SKIPPED = 'COVERED_SKIPPED'
MISSING = 'MISSING'
OUT_OF_RULE = 'OUT_OF_RULE'
EXTRA = 'EXTRA'
#: ⚠⚠⚥⚠▣ **⚠ §5.169 新增第六态：归属没人判** ——
#: ⚠ **「射程外」必须逐条写明理由** ⇒ ⇒ **⇒ 任何一个没被盖住的脚本 ⇒ ⇒ 就是这一态**
#: ⇒ ⇒ ⚠ **⇒ 它不是「不在射程内」⇒ ⇒ 它是「没人判它在不在射程内」**
UNCLASSIFIED = 'UNCLASSIFIED'

#: ⚠ **机读输出的旗标**（⚠ 清单里带上它 ⇒ ⇒ 读数才真的落进包里）
JSON_FLAG = '--json'


def candidate_paths(root=ROOT, globs=CANDIDATE_GLOBS):
    """⚠ **候选集**（⚠ 相对仓根的路径 ⇒ ⇒ **从实物推导** ⇒ ⇒ 不可能腐）。"""
    out = set()
    base = Path(root)
    for pattern in globs:
        for hit in glob.glob(str(base / pattern)):
            out.add(os.path.relpath(hit, str(base)))
    return sorted(out)


def extra_candidate_paths():
    """⚠ **显式声明的额外候选**（⚠ 相对仓根的路径）。"""
    return [rel for rel, _reason in DECLARED_EXTRA_CANDIDATES]


def candidate_set(root=ROOT, globs=CANDIDATE_GLOBS):
    """⚠ **候选集**（⚠ 从实物推导 ⇒ ⇒ 不可能腐）。

    ⚠⚠⚥⚠▣ **⚠ 「显式射程外」优先于命名约定** ——
    ⚠ 一个脚本被登记成【射程外】⇒ ⇒ **它就不再是候选** ⇒ ⇒ **否则同一个脚本两头都算**
    ⚠ ⇒ ⇒ ⚠ **【射程外】是唯一能推翻命名约定的那一层**（⚠ 否则那张表形同虚设）
    """
    non_candidates = {rel for rel, _ in DECLARED_NON_CANDIDATES}
    return (set(candidate_paths(root, globs)) | set(extra_candidate_paths())) - non_candidates


def script_inventory(root=ROOT, globs=CANDIDATE_GLOBS):
    """⚠⚠⚥ **逐个脚本归类**（⚠ §5.169）—— ⇒ ⇒ **归不了的 ⇒ ⇒ `UNCLASSIFIED`**。

    ⚠⚠⚥⚠▣ **⚠ 这一面走的是【整个 `scripts/` 目录】、不是【仓顶层那一层】** ——
    ⚠ **子目录里的 .py 也是仓里的脚本** ⇒ ⇒ ⚠ **⇒ ⇒ 不看它 ⇒ ⇒ 那它就【没有归属】**
    ⇒ ⇒ ⚠ **⇒ ⇒ 而「没有归属」正是这一面要消灭的东西**

    ⚠ **五类盖住整个目录**（⚠ 第六类＝没被盖住的）：
    - ⚠ **候选**（⚠ 命名约定 ＋ 显式声明的额外项）⇒ ⇒ **会被日常入口调**
    - ⚠ **探针**（⚠ `*_probe.py`）⇒ ⇒ **归巡检器那一层**
    - ⚠ **私有实现**（⚠ 仓顶层的 `_*`）⇒ ⇒ **模块**
    - ⚠ **显式射程外**（⚠ 逐条写了理由）⇒ ⇒ **故意排除**
    - ⚠ **子包那一层**（⚠ `scripts/<子目录>/**`）⇒ ⇒ **不是仓顶层的日常体检**
      ⇒ ⇒ ⚠ **⚠ 例外**：⚠ **名字像体检的（`*_audit.py`）不许被这条规则吃掉**
      ⇒ ⇒ ⚠ **⇒ ⇒ 那种落到「归属没人判」⇒ ⇒ 要有人显式登记**
    ⇒ ⇒ ⚠ **第六类：谁都没盖住 ⇒ ⇒ 「归属没人判」⇒ ⇒ 它【不是】不在射程内**
    """
    base = Path(root)
    scripts_dir = base / 'scripts'
    out = []
    if not scripts_dir.is_dir():
        return out
    candidates = candidate_set(root, globs)
    non_candidates = {rel for rel, _ in DECLARED_NON_CANDIDATES}
    for path in sorted(scripts_dir.rglob('*.py')):
        rel = os.path.relpath(str(path), str(base))
        name = path.name
        top_level = (path.parent == scripts_dir)
        if rel in candidates:
            kind = 'CANDIDATE'
        elif rel in non_candidates:
            kind = 'NON_CANDIDATE'
        elif any(fnmatch.fnmatch(rel, pat) for pat in PROBE_GLOBS):
            # ⚠⚠⚥ **「是探针」与「在哪儿」是两件事** ⇒ ⇒ 探针在哪一层都是探针
            kind = 'PROBE'
        elif top_level and any(fnmatch.fnmatch(rel, pat) for pat in HELPER_GLOBS):
            kind = 'HELPER'
        elif not top_level and not name.endswith(CANDIDATE_NAME_SUFFIX):
            kind = SUBDIR
        else:
            kind = UNCLASSIFIED
        out.append({'path': rel, 'kind': kind})
    return out


def registry_index(registry):
    """⚠ **清单按【路径】索引**（⚠ 路径才是那条链接 ⇒ ⇒ 名字只是别名）。"""
    index = {}
    for name, rel, args, skip_reason in registry:
        index[rel] = {'name': name, 'args': list(args) if args is not None else None,
                      'skip_reason': skip_reason}
    return index


def _captures_reading(args):
    """⚠ **被认领的这一条，【读数会不会真的落进包里】**（⚠ 三态不许折）。

    ⚠ `True` ＝ 请求了机读输出 · `False` ＝ 没请求 ⇒ ⇒ **调到了但读不到**
    ⚠ `None` ＝ 本次不跑 ⇒ ⇒ **不适用**
    """
    if args is None:
        return None
    return JSON_FLAG in [str(a) for a in args]


def audit(root=ROOT, registry=None, candidates=None, globs=CANDIDATE_GLOBS):
    """⚠ **判据**（⚠ 只读 ⇒ ⇒ 不改清单、不改任何声明面）。"""
    if registry is None:
        import daily_readings  # ⚠ 清单的唯一真源（⚠ 一个字节都不复制）
        registry = daily_readings.AUDIT_REGISTRY
    if candidates is None:
        candidates = sorted(candidate_set(root, globs))

    index = registry_index(registry)
    candidate_paths_set = set(candidates)

    rows = []
    for rel in candidates:
        hit = index.get(rel)
        if hit is None:
            rows.append({
                'path': rel,
                'name': Path(rel).stem,
                'state': MISSING,
                'registry_args': None,
                'skip_reason': None,
                'skip_reason_present': False,
                'captures_reading': False,
                'note': '⚠ 候选 ⇒ ⇒ 不在清单里 ⇒ ⇒ 故意排除还是忘了 ⇒ ⇒ 本判据分不出来',
            })
            continue
        args = hit['args']
        reason = hit['skip_reason']
        if args is None:
            state = COVERED_SKIPPED
            note = '⚠ 已登记本次不跑 ⇒ ⇒ 原因必须写出来'
        else:
            state = COVERED
            note = None
        rows.append({
            'path': rel,
            'name': hit['name'],
            'state': state,
            'registry_args': args,
            'skip_reason': reason,
            'skip_reason_present': bool(reason),
            'captures_reading': _captures_reading(args),
            'note': note,
        })

    registry_only = []
    for rel in sorted(index):
        if rel in candidate_paths_set:
            continue
        exists = (Path(root) / rel).is_file()
        state = OUT_OF_RULE if exists else EXTRA
        registry_only.append({
            'path': rel,
            'name': index[rel]['name'],
            'state': state,
            'registry_args': index[rel]['args'],
            'skip_reason': index[rel]['skip_reason'],
            'skip_reason_present': bool(index[rel]['skip_reason']),
            'captures_reading': _captures_reading(index[rel]['args']),
            'note': ('⚠ 清单里有、候选规则没覆盖 ⇒ ⇒ 规则的盲区'
                     if state == OUT_OF_RULE else
                     '⚠ 清单指向的文件不存在 ⇒ ⇒ 陈旧条目'),
        })

    counts = {COVERED: 0, COVERED_SKIPPED: 0, MISSING: 0, OUT_OF_RULE: 0, EXTRA: 0,
              UNCLASSIFIED: 0, SUBDIR: 0}
    for row in rows:
        counts[row['state']] = counts.get(row['state'], 0) + 1
    for row in registry_only:
        counts[row['state']] = counts.get(row['state'], 0) + 1

    inventory = script_inventory(root, globs)
    unclassified = [row['path'] for row in inventory if row['kind'] == UNCLASSIFIED]
    counts[UNCLASSIFIED] = len(unclassified)
    counts[SUBDIR] = len([row for row in inventory if row['kind'] == SUBDIR])
    inventory_counts = {}
    for row in inventory:
        inventory_counts[row['kind']] = inventory_counts.get(row['kind'], 0) + 1

    covered_rows = [r for r in rows if r['state'] in (COVERED, COVERED_SKIPPED)]
    missing_reasonless = [r['path'] for r in rows
                           if r['state'] == COVERED_SKIPPED and not r['skip_reason_present']]
    acknowledged_without_reading = [r['path'] for r in covered_rows
                                    if r['captures_reading'] is False]

    return {
        'tool': 'daily_reading_coverage_audit',
        'provenance': provenance(),
        'scope': {
            'candidate_globs': list(globs),
            'probe_globs': list(PROBE_GLOBS),
            'helper_globs': list(HELPER_GLOBS),
            'extra_candidates': [{'path': rel, 'reason': reason}
                                  for rel, reason in DECLARED_EXTRA_CANDIDATES],
            'non_candidates': [{'path': rel, 'reason': reason}
                               for rel, reason in DECLARED_NON_CANDIDATES],
        },
        'candidates': rows,
        'registry_only': registry_only,
        'inventory': inventory,
        'inventory_counts': inventory_counts,
        'counts': counts,
        'detail': {
            'candidate_count': len(rows),
            'registry_count': len(index),
            'acknowledged_count': len(covered_rows),
            'script_count': len(inventory),
            'missing_paths': [r['path'] for r in rows if r['state'] == MISSING],
            'skipped_without_reason': missing_reasonless,
            'acknowledged_without_reading': acknowledged_without_reading,
            'out_of_rule_paths': [r['path'] for r in registry_only
                                  if r['state'] == OUT_OF_RULE],
            'extra_paths': [r['path'] for r in registry_only if r['state'] == EXTRA],
            'unclassified_paths': unclassified,
        },
        'verdict': 'COMPLETE' if (not [r for r in rows if r['state'] == MISSING]
                                  and not missing_reasonless
                                  and not acknowledged_without_reading
                                  and not unclassified
                                  and not [r for r in registry_only
                                           if r['state'] == EXTRA]) else 'INCOMPLETE',
    }


def render(data):
    """⚠ **人看的摘要**（⚠ 两个面分开报）。"""
    counts = data.get('counts') or {}
    detail = data.get('detail') or {}
    lines = ['「日常入口的覆盖面」体检（只读 · 只产读数 · 不判红 · §5.168）']
    prov = data.get('provenance') or {}
    lines.append('出处：measured_from=%s · machine_id=%s · machine_node=%s'
                 % (prov.get('measured_from'), prov.get('machine_id'),
                    prov.get('machine_node')))
    lines.append('裁决：%s' % data.get('verdict'))
    lines.append('候选 %s 条 · 清单 %s 条 · 已认领 %s 条'
                 % (detail.get('candidate_count'), detail.get('registry_count'),
                    detail.get('acknowledged_count')))
    lines.append('状态：覆盖 %s · 登记跳过 %s · 未认领 %s · 规则盲区 %s · 陈旧条目 %s'
                 % (counts.get(COVERED, 0), counts.get(COVERED_SKIPPED, 0),
                    counts.get(MISSING, 0), counts.get(OUT_OF_RULE, 0),
                    counts.get(EXTRA, 0)))
    missing = detail.get('missing_paths') or []
    if missing:
        lines.append('⚠ 未被认领的候选（⚠ 分不出「故意排除」还是「忘了」）：')
        for path in missing:
            lines.append('   · %s' % path)
    blind = detail.get('out_of_rule_paths') or []
    if blind:
        lines.append('⚠ 规则盲区（⚠ 在清单里、但候选规则没覆盖）：')
        for path in blind:
            lines.append('   · %s' % path)
    extra = detail.get('extra_paths') or []
    if extra:
        lines.append('⚠ 陈旧条目（⚠ 清单指向的文件不存在）：')
        for path in extra:
            lines.append('   · %s' % path)
    reasonless = detail.get('skipped_without_reason') or []
    if reasonless:
        lines.append('⚠ 登记了「跳过」但没写原因（⚠ 那不算认领）：')
        for path in reasonless:
            lines.append('   · %s' % path)
    silent = detail.get('acknowledged_without_reading') or []
    if silent:
        lines.append('⚠⚠⚥ 被认领、但【没请求机读输出】⇒ ⇒ 调到了却读不到：')
        for path in silent:
            lines.append('   · %s' % path)
    unclassified = detail.get('unclassified_paths') or []
    if unclassified:
        lines.append('⚠⚠⚥⚠▣ 归属没人判的脚本（⚠ 那不是「不在射程内」，⚠ 是「没人判它在不在」）：')
        for path in unclassified:
            lines.append('   · %s' % path)
    inv = data.get('inventory_counts') or {}
    if inv:
        lines.append('目录面 %s 个脚本 · 候选 %s · 探针 %s · 私有实现 %s · 显式射程外 %s · 子包 %s · 归属没人判 %s'
                     % (detail.get('script_count'), inv.get('CANDIDATE', 0),
                        inv.get('PROBE', 0), inv.get('HELPER', 0),
                        inv.get('NON_CANDIDATE', 0), inv.get(SUBDIR, 0),
                        inv.get(UNCLASSIFIED, 0)))
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「日常入口的覆盖面」体检（只读 · §5.168）')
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
