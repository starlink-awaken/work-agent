#!/usr/bin/env python3
"""**「章节锚点」的外部入口审计** —— 外来章节号那条规则**从来没看过用户入口文件**（只读 · §5.133）

⚠⚠⚥⚠▣ **这一波问的是「§5.116 / §5.117 那两条判据，⚠ 它们看得见多少」**

⚠ §5.116（外来章节号必须带来源标注）与 §5.117（指向能不能落地）
  ⇒ ⇒ 都是**只读方案文档自己**的判据（⚠ 守卫 `plan_coverage_probe`）
  ⇒ ⇒ ⇒ **用户入口文件（`AGENTS.md` 台账 ＋ `tasks/USER-ACTIONS.md` 行动页）从来没被扫过**
  ⇒ ⇒ ⇒ ⚠ **而读者按号找节，是从入口文件开始的**

⚠⚠⚥⚠▣ **⚠ 实测（§5.133 取证 · `measured_from 2026-10-28T00:30:00Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64`）**
  ⇒ ⇒ ⚠ `AGENTS.md` 台账里 **3 条**外来章节号引用，⚠ **守卫一条都没看见**
  ⇒ ⇒ ⚠ `tasks/USER-ACTIONS.md` 里 **9 条**，⚠ **守卫一条都没看见**
  ⇒ ⇒ ⚠⚠⚥ **其中 1 条是真洞**：⚠ `AGENTS.md` 台账里裸写着 `§5.92`
    ⇒ ⇒ 而 `§5.92` 在本方案里**不存在**（⚠ 本方案 `§5.x` 序列是 5.85–5.88 ⇒ 5.94–5.132）
    ⇒ ⇒ ⚠⚠⚥ **它指的是 `Studio §5.92`**（⚠ 上游 PR #153 —— ⚠ 计划文档 11686 / 11750 行可证）
    ⇒ ⇒ ⇒ **⇒⇒⇒ 同名不同物**：⚠ 读者按号找节会落到**另一份文档**的节上
  ⇒ ⇒ ⚠⚠⚥ **而「另外那几条」不是洞，是【判据认不出】** ——
    ⇒ ⇒ ⚠ 6 条带**相邻路径**（⚠ `docs/WISP-CUTOVER.md` §2.1/§2.2/§2.3/§2.4 ＋ `docs/MBP-NAT-ANCHOR.md` §2.3）
      ⇒ ⇒ ⚠ **守卫那份「来源名清单」只有 5 个条目 ⇒ ⇒ 清单落后于现实**
      ⇒ ⇒ ⚠ ⇒ **「判据认不出」≠「没标注」**
    ⇒ ⇒ ⚠ 2 条的来源名在**上一行**（⚠ 守卫的规则要求【紧邻】⇒ ⇒ 那 2 条确实不合规）
    ⇒ ⇒ ⚠ 1 条是**反例句**（⚠ 「不能假设有 §12」）· 1 条是**占位号**（⚠ `§5.900`）

⚠ **只读**：⚠ 只读方案文档 ＋ 入口文档 ＋ 守卫自己的读数
⚠ ⇒ ⇒ **不写任何文件、不改任何判据、不改守卫那份清单**
⚠ ⇒ ⇒ ⚠ **「清单落后」这件事，本判据只【报数】**（⚠ 改那份清单 = 改判据 ⇒ ⇒ 要点头）

⚠⚠⚥ **守卫的那份实现，⚠ 本判据【引】它、一个字都不复制**（⚠ 同推广规则第三百二十六版）
⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 「哪些是外来号」这个答案，⚠ 必须由守卫自己回答**

⚠⚠⚥ **⚠ 影子文档法**：⚠ 把【方案文档全文】放在前面、入口文档放在后面
  ⇒ ⇒ ⚠ **守卫自己算出本方案的号空间**（⚠ 本判据不重算）
  ⇒ ⇒ ⚠ ⚠ **入口文档里的 `#` 全被抹成空格** ⇒ ⇒ **入口文档不许定义号**
    （⚠ 否则入口文档的标题会把外来号「洗成本方案的号」⇒ ⇒ ⇒ **假绿**）

⚠⚠⚥ **⚠ 三个桶不许折成一个**（⚠ 「同名」不等于「同一个东西」）：
  ⇒ ⇒ ⚠ `annotated` —— **守卫认得** ⇒ ⇒ 合规
  ⇒ ⇒ ⚠ `unregistered_source` —— **指名了来源，⚠ 但不在守卫那份清单里**
    ⇒ ⇒ ⚠ ⇒ **这是【判据认不出】，⚠ 不是「没标注」** ⇒ ⇒ ⇒ **假红的根因在清单**
  ⇒ ⇒ ⚠ `no_source_token` —— **连来源形状都没有** ⇒ ⇒ ⚠ **候选**
    ⇒ ⇒ ⚠ ⇒ **候选 ≠ 洞**（⚠ 可能是字面量、可能是反例句、可能真指别处）
    ⇒ ⇒ ⚠ ⇒ ⇒ **本判据不下「是洞」这个结论** ⇒ ⇒ ⇒ 只报位置 ＋ 上下文

⚠⚠⚥ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ CI 上的真闸是合同测试**

用法：
    python3 scripts/section_pointer_audit.py
    python3 scripts/section_pointer_audit.py --json
    python3 scripts/section_pointer_audit.py --entry-doc docs/EXAMPLE.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

#: ⚠ 守卫模块的**名字**（⚠ 不是路径 ⇒ 路径由脚本自身位置推导）
GUARD_MODULE = 'plan_coverage_probe'

#: ⚠ 根目录的【入口文档】（⚠ markdown 名 ⇒ **不是 Python 源文件路径字面量**）
ROOT_ENTRY_DOCS = ('AGENTS.md', 'README.md', 'CLAUDE.md')

#: ⚠⚠⚥ **「指名了来源」的形状** —— ⚠ **不依赖守卫那份硬编码清单**
#:   ⚠ **为什么要有它**：⚠ 守卫的 `FOREIGN_SECTION_SOURCES` 只有 5 个条目
#:     ⇒ ⇒ 清单落后于现实 ⇒ ⇒ **直接扩规则会立刻得到约 10 条假红**
#:     ⇒ ⇒ ✅ **⇒ 本判据把「来源名」从【名单】放宽成【形状】**
#:       ⇒ ⇒ **名单里的** ⇒ 「合规」
#:       ⇒ ⇒ **形状对但名单没有的** ⇒ 「判据认不出」⇒ ⇒ **假红根因**
#:       ⇒ ⇒ **连形状都没有的** ⇒ ⇒ ⇒ 「候选」
#:   ⚠ **形状必须保守**（⚠ **假绿优先堵**）：⚠ 扩展名白名单是闭集
SOURCE_TOKEN_RE = re.compile(
    r'(?<![\w./-])'
    r'(?:[\w.-]+/)*'
    r'[\w.-]+\.(?:md|markdown|txt|py|sh|json|ya?ml|toml|ini|cfg|conf|log|fw|plist)'
    r'(?![\w.-])')

#: ⚠ 三个桶的名字（⚠ **桶名指的是【哪一侧独有】** —— ⚠ 名字有歧义就是假读数）
BUCKET_ANNOTATED = 'annotated'
BUCKET_UNREGISTERED = 'unregistered_source'
BUCKET_CANDIDATE = 'no_source_token'


def load_guard():
    """把守卫那份实现【引】进来（⚠ **一个字都不复制**）。

    ⚠⚠⚥ **⚠ 为什么必须引**：⚠ 「哪些号是外来的」只有一个答案
    ⇒ ⇒ ⇒ **⇒⇒⇒ 复制一份实现 ⇒ ⇒ 新判据会自己漂 ⇒ ⇒ ⇒ 那就是【第二个真相】**
    """
    path = Path(__file__).resolve().parent / (GUARD_MODULE + '.py')
    spec = importlib.util.spec_from_file_location(GUARD_MODULE, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read(path):
    try:
        with io.open(str(path), encoding='utf-8') as fh:
            return fh.read(), 'OK'
    except FileNotFoundError:
        return None, 'MISSING'
    except OSError:
        return None, 'FAILED'


def mask_headings(text):
    """把入口文档里的 `#` **全**抹成空格（⚠ **等长** ⇒ 行号不变）。

    ⚠⚠⚥ **⚠ 为什么必须抹** ——
      ⚠ 守卫算「本方案的号空间」时，**只认标题行**
      ⇒ ⇒ **入口文档的标题也会去定义号**
      ⇒ ⇒ ⚠ **入口文档要是有一行 `## 4.5 集群`，⚠ `§4.5` 就会被「洗成」本方案的号**
      ⇒ ⇒ ⇒ **⇒⇒⇒ 那是假绿**（⚠ **假绿优先堵**）
    ⇒ ⇒ ✅ **⇒ 抹掉入口文档的 `#` ⇒ ⇒ 它就永远定义不了号**

    ⚠ **⚠ 抹 `#` 不影响 `§N` 的识别**（⚠ `§N` 里没有 `#`）
    ⚠ ⇒ ⇒ **外来号一个都不会少** ⇒ ⇒ **不是掩盖**
    """
    return text.replace('#', ' ')


def context_window(text, start, end, width=70):
    """取一个引用**周围**的一小段（⚠ 不是行首）。

    ⚠⚠⚥ **⚠ 为什么不用行首** ——
      ⚠ 入口文件里有**超长行**（⚠ `AGENTS.md` 的台账一行上千字）
      ⇒ ⇒ **行首前 200 字里根本没有那个引用**
      ⇒ ⇒ ⇒ **那报出来的「上下文」跟被指的东西无关** ⇒ ⇒ ⇒ **读者会看错**
    ⇒ ⇒ ✅ **⇒ 以引用为中心取窗口** ⇒ ⇒ **看得见它到底在说什么**
    """
    left = max(0, start - width)
    right = min(len(text), end + width)
    prefix = '…' if left > 0 else ''
    suffix = '…' if right < len(text) else ''
    return (prefix + text[left:right].strip() + suffix).strip()


def nearest_source_token(stripped_line, position, guard):
    """在位置**之前**找【最近的】来源形状 token。

    ⚠⚠⚥ **⚠ 口径必须与守卫【同款】** ——
      ① **不许夹汉字**（⚠ 夹了 ⇒ 那是「另一句话里的另一个号」）
      ② **间隔不许超过 `FOREIGN_SOURCE_MAX_GAP`**（⚠ 超了 ⇒ 那个来源名配到的
        其实是【另一句】的号）
    ⇒ ⇒ ⚠ **这两个上限都引守卫那份**（⚠ 不复制、不另定）

    ⚠ **返回** `(起点, token)` 或 `None`
    """
    before = stripped_line[:position]
    best = None
    for match in SOURCE_TOKEN_RE.finditer(before):
        gap = before[match.end():]
        if guard.CJK_IDEOGRAPH_RE.search(gap):
            continue
        if len(gap) > guard.FOREIGN_SOURCE_MAX_GAP:
            continue
        if best is None or match.start() > best[0]:
            best = (match.start(), match.group(0))
    return best


def own_numbers(guard, plan_text, candidates):
    """候选号里，**哪些是本方案自己的号**（⚠ **问守卫**，⚠ 不自己算标题行）。

    ⚠⚠⚥ **⚠ 为什么这么绕** ——
      ⚠ 守卫的号空间是它的**内部变量**（⚠ 没有暴露出来）
      ⇒ ⇒ **⇒⇒⇒ 复制它那份标题正则 = 造【第二个真相】** ⇒ ⇒ ⇒ **不许**
      ⇒ ⇒ ✅ **⇒ 改问【守卫自己】** ——
        ① **探针行** = 把候选号逐个写成 `§N`，接到方案文档后面
        ② **守卫说它是外来号** ⇒ ⇒ **它不是本方案的号**
        ③ **守卫没说** ⇒ ⇒ **它就是**
      ⇒ ⇒ **⇒⇒⇒ 全程只【引】守卫，⚠ 一个正则都不复制**

    ⚠ **返回**：本方案自己的号（⚠ `set`）；⚠ 读不到 ⇒ ⇒ `None`（⚠ 不许折成空集）
    """
    if plan_text is None:
        return None
    unique = []
    seen = set()
    for number in candidates:
        if number not in seen:
            seen.add(number)
            unique.append(number)
    if not unique:
        return set()
    probe = '\n'.join('§%s' % number for number in unique)
    shadow = plan_text + '\n' + probe
    result = guard.audit_foreign_section_refs(shadow)
    if not result.get('readable'):
        return None
    foreign = set()
    for ref in result.get('refs') or []:
        foreign.add(ref.get('number'))
    return set(unique) - foreign


def classify_refs(guard, plan_text, entry_text, entry_rel):
    """入口文档 ⇒ **外来章节号引用的逐条读数**（⚠ 三桶分开）。

    ⚠⚠⚥ **⚠ 影子文档法** ——
      ① 影子 = **方案文档全文** ＋ **入口文档（`#` 已抹）**
      ② ⇒ ⇒ **守卫自己算出本方案的号空间**（⚠ 本判据不重算）
      ③ ⇒ ⇒ **只取落在入口文档那几行上的读数**（⚠ 行号减回去）
    """
    shadow = plan_text + '\n' + mask_headings(entry_text)
    offset = len(plan_text.split('\n'))
    result = guard.audit_foreign_section_refs(shadow)
    if not result.get('readable'):
        return None
    entry_lines = entry_text.split('\n')
    # ⚠⚠⚥ **⚠ 逐行对齐守卫的读数与实际出现位置** ——
    #   ⚠ 守卫的 `refs` 里**没有列号** ⇒ ⇒ 得自己把「第几处」对上
    #   ⚠ ⚠ **对齐为什么无歧义**：⚠ 守卫的取舍**只看号**
    #     ⇒ ⇒ **同一个号在同一行里的每一处，地位完全一样**
    #     ⇒ ⇒ ⇒ **⇒ 按号配对 ⇒ ⇒ 配出来的位置一定是真的**
    by_line = {}
    for ref in result.get('refs') or []:
        line = ref.get('line')
        if not isinstance(line, int) or line <= offset:
            continue  # ⚠ 那是方案文档自己的行 ⇒ 不算入口文件的
        by_line.setdefault(line - offset, []).append(ref)
    out = []
    for local in sorted(by_line):
        text = entry_lines[local - 1] if 0 < local <= len(entry_lines) else ''
        stripped = guard._mask_backtick_section_refs(text)
        occurrences = list(guard.FOREIGN_SECTION_REF_RE.finditer(stripped))
        used = 0
        for ref in by_line[local]:
            number = ref.get('number')
            found = None
            for index in range(used, len(occurrences)):
                if occurrences[index].group(1) == number:
                    found = occurrences[index]
                    used = index + 1
                    break
            item = {
                'file': entry_rel,
                'line': local,
                'number': number,
                'guard_annotated': bool(ref.get('annotated')),
                'guard_source': ref.get('source'),
                'text': text.strip()[:200],
            }
            if found is None:
                # ⚠ 对不上位置 ⇒ ⚠ **不可判** ⇒ ⇒ **不许折成「没指名」**
                item['bucket'] = None
                item['source_token'] = None
                item['context'] = item['text']
                out.append(item)
                continue
            item['context'] = context_window(text, found.start(), found.end())
            if item['guard_annotated']:
                item['bucket'] = BUCKET_ANNOTATED
                item['source_token'] = ref.get('source')
                out.append(item)
                continue
            # ⚠⚠⚥ **守卫没认出来** ⇒ ⇒ 问【它到底有没有指名来源】
            token = nearest_source_token(stripped, found.start(), guard)
            if token is None:
                item['bucket'] = BUCKET_CANDIDATE
                item['source_token'] = None
            else:
                item['bucket'] = BUCKET_UNREGISTERED
                item['source_token'] = token[1]
            out.append(item)
    return out


def classify_pointers(guard, plan_text, entry_text, entry_rel):
    """入口文档 ⇒ **跨节指向**的读数（⚠ 引守卫那份 §5.117）。

    ⚠⚠⚥ **⚠ 局部指向在入口文档里【不可判】** ——
      ⚠ 守卫按【当前所在节】解析局部指向
      ⇒ ⇒ **入口文档没有「本节」** ⇒ ⇒ **解析不出来**
      ⇒ ⇒ ⇒ **⇒⇒⇒ 那不是「零」⇒ ⇒ 是【不可判】** ⇒ ⇒ ⚠ 只报数、不下结论
    """
    shadow = plan_text + '\n' + mask_headings(entry_text)
    offset = len(plan_text.split('\n'))
    result = guard.audit_subsection_integrity(shadow)
    if not result.get('readable'):
        return None
    dangling = []
    ambiguous = []
    for item in result.get('dangling_pointers') or []:
        line = item.get('line')
        if isinstance(line, int) and line > offset:
            copy = dict(item)
            copy['file'] = entry_rel
            copy['line'] = line - offset
            dangling.append(copy)
    for item in result.get('ambiguous_pointers') or []:
        line = item.get('line')
        if isinstance(line, int) and line > offset:
            copy = dict(item)
            copy['file'] = entry_rel
            copy['line'] = line - offset
            ambiguous.append(copy)
    # ⚠ 局部指向：⚠ **数得出来**（⚠ 用守卫那份正则）⚠ 但【判不出来】
    local_count = 0
    for raw in entry_text.split('\n'):
        local_count += len(guard.LOCAL_POINTER_RE.findall(raw))
    return {
        'cross_dangling': dangling,
        'cross_ambiguous': ambiguous,
        'local_pointer_count': local_count,
        'local_pointer_decidable': False,
        'local_pointer_note': (
            '⚠ 入口文档没有「本节」⇒ ⇒ 局部指向【不可判】⇒ ⇒ '
            '⚠ 只报个数，⚠ 不许当成「零缺陷」'),
    }


def default_entry_docs(guard):
    """默认审计的【入口文档】⇒ ⚠ **按角色推导**，⚠ 不写死绝对路径。

    ⚠ ① 行动页（⚠ **守卫自己认得那份** ⇒ 路径引守卫那份常量）
    ⚠ ② 根目录的入口 markdown（⚠ `AGENTS.md` / `README.md` / `CLAUDE.md`）
    """
    docs = [guard.ACTIONS_DOC]
    for name in ROOT_ENTRY_DOCS:
        docs.append(name)
    return docs


def audit(root=ROOT, plan_doc=None, entry_docs=None, now=None):
    """**入口审计** ⇒ 读数。

    ⚠⚠⚥ **三态不许折**：⚠「读不到」≠「没有」≠「不可判」
    ⚠ ⇒ ⇒ 拿不到的一律 `None`（⚠ 空列表是【一个都没有】的断言，⚠ 不许用来装「不可判」）
    """
    guard = load_guard()
    plan_rel = plan_doc or guard.PLAN_DOC
    plan_path = Path(root) / plan_rel
    plan_text, plan_status = _read(plan_path)
    out = {
        'plan': {'path': str(plan_path), 'read': plan_status},
        'entry_files': [],
    }
    if plan_text is None:
        out['verdict'] = 'UNVERIFIABLE'
        out['detail'] = ('读不到方案文档 ⇒ **不可判**'
                         '（⚠ 读不到 ≠ 0 ≠ 空）')
        out['provenance'] = provenance(now)
        return out

    rels = list(entry_docs) if entry_docs else default_entry_docs(guard)
    buckets = {BUCKET_ANNOTATED: 0, BUCKET_UNREGISTERED: 0,
               BUCKET_CANDIDATE: 0}
    candidates = []
    unregistered = []
    plan_refs = guard.audit_foreign_section_refs(plan_text)
    plan_foreign = plan_refs.get('foreign_refs') if plan_refs.get('readable') else None
    # ⚠⚠⚥ **号空间有多大**（⚠ 问守卫，⚠ 不自己算标题行）
    plan_candidates = []
    _seen_numbers = set()
    for _match in guard.FOREIGN_SECTION_REF_RE.finditer(plan_text):
        _number = _match.group(1)
        if _number not in _seen_numbers:
            _seen_numbers.add(_number)
            plan_candidates.append(_number)
    plan_own = own_numbers(guard, plan_text, plan_candidates)
    entry_foreign_total = 0
    undecidable = 0

    for rel in rels:
        path = Path(root) / rel
        text, status = _read(path)
        record = {'path': str(path), 'rel': rel, 'read': status}
        if text is None:
            record['foreign_refs'] = None
            record['pointers'] = None
            record['note'] = '⚠ 读不到 ⇒ **不可判**（⚠ 不许折成 0）'
            out['entry_files'].append(record)
            undecidable += 1
            continue
        refs = classify_refs(guard, plan_text, text, rel)
        pointers = classify_pointers(guard, plan_text, text, rel)
        record['foreign_refs'] = refs
        record['pointers'] = pointers
        out['entry_files'].append(record)
        if refs is None:
            undecidable += 1
            continue
        entry_foreign_total += len(refs)
        for ref in refs:
            bucket = ref.get('bucket')
            if bucket is None:
                undecidable += 1
                continue
            buckets[bucket] += 1
            if bucket == BUCKET_CANDIDATE:
                candidates.append(ref)
            elif bucket == BUCKET_UNREGISTERED:
                unregistered.append(ref)

    out['buckets'] = buckets
    out['candidates'] = candidates
    out['unregistered_sources'] = unregistered
    out['counts'] = {
        'entry_files_total': len(rels),
        'entry_files_readable': len(rels) - undecidable,
        'plan_foreign_refs': plan_foreign,
        'entry_foreign_refs_total': entry_foreign_total,
        'plan_section_numbers_total': len(plan_candidates),
        'plan_own_section_numbers': (len(plan_own)
                                     if plan_own is not None else None),
    }

    # ── ⚠⚠⚥ **稳定数 vs 会变的数**（⚠ 推广规则第三百三十九版）
    #   ⚠ **结论只许挂在稳定数上**；⚠ 绝对数必须带 `measured_from` 读
    out['stable'] = {
        'blind_spot_exists': entry_foreign_total > 0,
        'guard_source_list_is_stale': buckets[BUCKET_UNREGISTERED] > 0,
        'guard_scope_excludes_entry_files': True,
    }
    out['volatile'] = {
        'plan_foreign_refs': plan_foreign,
        'entry_foreign_refs_total': entry_foreign_total,
        'annotated': buckets[BUCKET_ANNOTATED],
        'unregistered_source': buckets[BUCKET_UNREGISTERED],
        'no_source_token': buckets[BUCKET_CANDIDATE],
    }

    out['verdict'] = 'READ'
    out['detail'] = (
        '入口文件 %d 份（⚠ 读不到 %d 份 ⇒ **不可判**）；守卫只看方案文档 ⇒ '
        '⚠ 入口文件里的外来章节号引用 %d 条守卫一条都看不见；'
        '三桶：合规 %d · ⚠ 判据认不出 %d · ⚠ 候选 %d'
        % (len(rels), undecidable, entry_foreign_total,
           buckets[BUCKET_ANNOTATED], buckets[BUCKET_UNREGISTERED],
           buckets[BUCKET_CANDIDATE]))
    out['provenance'] = provenance(now)
    return out


# ────────────────────────────────────────────────────────────── 渲染

def render(data):
    lines = []
    prov = data.get('provenance') or {}
    lines.append('=== 「章节锚点」的外部入口审计 ===')
    lines.append('measured_from=%s  machine_id=%s  machine_node=%s' % (
        prov.get('measured_from'), prov.get('machine_id'), prov.get('machine_node')))
    if data.get('verdict') == 'UNVERIFIABLE':
        lines.append('⚠ %s' % data.get('detail'))
        return '\n'.join(lines)
    counts = data.get('counts') or {}
    buckets = data.get('buckets') or {}
    lines.append('入口文件 %s 份（读得到 %s · ⚠ 不可判 %s）' % (
        counts.get('entry_files_total'), counts.get('entry_files_readable'),
        counts.get('entry_files_total') - (counts.get('entry_files_readable') or 0)))
    lines.append('')
    lines.append('⚠⚠ 守卫只读方案文档 ⇒ 入口文件里的外来章节号引用 **%s 条** 守卫一条都看不见' % (
        counts.get('entry_foreign_refs_total'),))
    lines.append('   （方案文档自己：%s 条 —— ⚠ 那是【守卫看得见的那一半】）' % (
        counts.get('plan_foreign_refs'),))
    lines.append('')
    lines.append('--- 三个桶（⚠ 不许折成一个）---')
    lines.append('  合规（守卫认得）            = %s' % buckets.get(BUCKET_ANNOTATED))
    lines.append('  ⚠ 判据认不出（来源名没登记） = %s' % buckets.get(BUCKET_UNREGISTERED))
    lines.append('  ⚠ 候选（连来源形状都没有）   = %s' % buckets.get(BUCKET_CANDIDATE))
    lines.append('')
    unregistered = data.get('unregistered_sources') or []
    if unregistered:
        lines.append('--- ⚠ 「判据认不出」逐条（⚠ 根因在守卫那份清单，⚠ 不在文档）---')
        for item in unregistered:
            lines.append('  %s:%s  §%s  ←  %s' % (
                item.get('file'), item.get('line'), item.get('number'),
                item.get('source_token')))
    candidates = data.get('candidates') or []
    if candidates:
        lines.append('')
        lines.append('--- ⚠ 候选（⚠ 候选 ≠ 洞；⚠ 本判据不下结论）---')
        for item in candidates:
            lines.append('  %s:%s  §%s' % (
                item.get('file'), item.get('line'), item.get('number')))
            lines.append('      %s' % (item.get('context') or '')[:160])
    lines.append('')
    stable = data.get('stable') or {}
    lines.append('--- ⚠ 稳定数（⚠ 结论只许挂在这些上）---')
    for key in sorted(stable):
        lines.append('  %s = %s' % (key, stable[key]))
    return '\n'.join(lines)


def _parse_now(text):
    if not text:
        return None
    value = text.strip()
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    try:
        return dt.datetime.fromisoformat(value)
    except ValueError:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「章节锚点」的外部入口审计（只读 · §5.133）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--plan-doc', default=None,
                        help='⚠ 方案文档路径（⚠ 相对 root）')
    parser.add_argument('--entry-doc', action='append', default=None,
                        help='⚠ 入口文档（⚠ 相对 root；⚠ 可重复）')
    parser.add_argument('--now', default=None, help='⚠ 测量时刻（ISO 8601）')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root, plan_doc=args.plan_doc,
                 entry_docs=args.entry_doc, now=_parse_now(args.now))
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
