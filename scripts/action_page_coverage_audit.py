#!/usr/bin/env python3
"""**「行动页」的覆盖面审计** —— 守卫说「全部可达」，⚠ 而它只看得到一部分（只读 · §5.132）

⚠⚠⚥⚠▣ **这一波问的是「§9 行动页那个守卫，⚠ 它看得见多少」**

⚠ §5.32 给 §9 行动页接了机检（`scripts/plan_coverage_probe.py`）—— 四条判据：
  ① **漏项** —— 「方案产生且未完成」的待办，必须能从 §9 到达
  ② **幽灵** —— §9 引用的编号，USER-ACTIONS 里必须真实存在
  ③ **角度个数** ④ **条数自洽**

⚠⚠⚥⚠▣ **⚠ 实测答案是：⚠ ① 那条的覆盖面，⚠ 恰好落在判据自身认不出来的那一侧**
  ⇒ ⇒ 「方案产生」的判据 = **条目正文引用了本方案文档的【文件名】**
  ⇒ ⇒ 而最近几波新写的行动项，⚠ **只引【小节号】**（⚠ `§5.131`）不引文件名
  ⇒ ⇒ ⇒ **⇒⇒ 于是它们【不被 ① 覆盖】⇒ ⇒ ⇒ 「漏项」检查根本不会点到它们**
  ⇒ ⇒ ⇒ ⚠ **而它们【是】方案产生的** ⇒ ⇒ ⇒ **⇒⇒⇒ 判据的口径，⚠ 在【新写的】那一侧失效了**

⚠⚠⚥⚠▣ **⚠ 实测（`measured_from 2026-10-27T21:40:00Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64`）**
  ⇒ ⇒ USER-ACTIONS **81** 条（⚠ 未完成 **60** · 已完成 **21**）
  ⇒ ⇒ §9 声明行引用 **45** 个编号；守卫自述「**40 条方案待办全部可达**」
  ⇒ ⇒ ⚠⚠⚥ **挂着的是 60 条，⚠ 守卫只覆盖 40 条 ⇒ ⇒ ⇒ 「绿」比它的覆盖面宽**
  ⇒ ⇒ ⚠ **⚠ 订正（`measured_from 2026-10-27T23:39:22Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64`）**：
  ⇒ ⇒ ⚠ 另一条会话在这期间**把 #18 与 #20 收了**（⚠ `- [x]`）⇒ ⇒ 总条目 **83** · 未完成 **60** · 已完成 **23**
  ⇒ ⇒ §9 声明行引用 **45** 个编号 · 守卫覆盖 **45** 条 ⇒ ⇒ ⚠ **「绿」比覆盖面宽 15 条**（⚠ 洞一点没变小）
  ⇒ ⇒ ⚠⚠⚥ **⚠ 稳定的数是【宽 15 条】**；⚠ 那些绝对数会随别的会话完成条目而变
    ⇒ ⇒ ⇒ **⇒⇒⇒ 所以绝对数必须带 `measured_from` 读，⚠ 结论只许挂在稳定数上**
  ⇒ ⇒ ⚠ **14** 条条目引了【本方案【真实存在】的小节号】却没引文件名 ⇒ ⇒ **13 条还挂着**
  ⇒ ⇒ ⚠⚠⚥ 其中 **#62–#69 / #71–#75** ⇒ ⇒ **最近几波的行动项几乎全在这个类里**
  ⇒ ⇒ ⚠⚠⚥ **危害（单独验，⚠ 本判据自己会验）**：把 **#75** 从声明行拿掉
  ⇒ ⇒ ⇒ **守卫的 verdict 仍是 `CONSISTENT`** ⇒ ⇒ ⇒ **⇒⇒⇒ 「看得见的」也能悄悄掉下去**

⚠ **只读**：⚠ 只读方案文档 ＋ USER-ACTIONS ＋ 守卫自己的读数
⚠ ⇒ ⇒ **不写任何文件、不改声明行、不改任何判据**
⚠ ⇒ ⇒ ⚠ 「拿掉一条还绿吗」那个实验是**在内存里**做的（⚠ 不碰磁盘）

⚠⚠⚥ **⚠ 守卫的那份实现，⚠ 本判据【引】它、一个字都不复制**（⚠ 推广规则第三百二十六版的同族）
⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 「拿掉一条还绿吗」的答案，⚠ 必须由守卫自己回答**

⚠⚠⚥ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ CI 上的真闸是合同测试**

用法：
    python3 scripts/action_page_coverage_audit.py
    python3 scripts/action_page_coverage_audit.py --json
"""
from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源

#: ⚠ 守卫模块的**名字**（⚠ 不是路径 ⇒ 路径由脚本自身位置推导）
GUARD_MODULE = 'plan_coverage_probe'

#: ⚠ 小节号的引用形态（⚠ 卡边界 ⇒ 不许把 `§5.1310` 切出来）
SECTION_REF_RE = re.compile(r'§(\d+(?:\.\d+)+)(?![\d.])')

#: ⚠ 本方案文档里【真实存在】的小节号 ⇒ ⚠ **只认标题行**
#: ⚠ **为什么不用「文档里出现过 §N.M」**：⚠ 外来章节号在正文里也会被引
#: ⚠ ⇒ ⇒ 那是【别的仓的】号 ⇒ ⇒ ⇒ 「外来章节号必须带来源标注」的同族纪律
SECTION_HEADING_RE = re.compile(r'^#{2,4}\s*(\d+(?:\.\d+)*)', re.M)


def load_guard():
    """把守卫那份实现【引】进来（⚠ **一个字都不复制**）。

    ⚠⚠⚥ **⚠ 为什么必须引**：⚠ 「拿掉一条还绿吗」的答案，⚠ 只有守卫自己能回答
    ⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 复制一份实现 ⇒ ⇒ 新判据会自己漂 ⇒ ⇒ ⇒ 那就是【第二个真相】**
    """
    path = Path(__file__).resolve().parent / (GUARD_MODULE + '.py')
    spec = importlib.util.spec_from_file_location(GUARD_MODULE, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read(path):
    try:
        return io.open(str(path), encoding='utf-8').read(), 'OK'
    except FileNotFoundError:
        return None, 'MISSING'
    except OSError:
        return None, 'FAILED'


def plan_section_numbers(plan_text):
    """本方案文档里【真实存在】的小节号（⚠ 按【内容】认，⚠ 不按名字）。

    ⚠⚠⚥ **⚠ 只认标题行** —— ⚠ 正文里出现的 `§N.M` 可能是**外来章节号**
    ⚠ ⇒ ⇒ 那是别的仓的号 ⇒ ⇒ 拿它当「本方案产生的」就是假读数。
    """
    if not plan_text:
        return set()
    return set(SECTION_HEADING_RE.findall(plan_text))


def item_bodies(ua_text, guard):
    """USER-ACTIONS 每个条目 ⇒ **(编号, 勾选态, 正文)**（⚠ 用守卫自己的正则）。

    ⚠⚠⚥ **⚠ 口径必须与守卫一致** ⇒ ⇒ **⇒⇒ 用守卫那份 `ACTION_ITEM_RE`**
    ⚠ ⇒ ⇒ ⇒ 否则本判据数出来的条目数会和守卫数出来的对不上。
    """
    out = []
    if not ua_text:
        return out
    matches = list(guard.ACTION_ITEM_RE.finditer(ua_text))
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(ua_text)
        out.append({
            'id': match.group(2),
            'done': match.group(1).lower() == 'x',
            'body': ua_text[match.start():end],
        })
    return out


def citation_shape(body, plan_basename, plan_sections):
    """一个条目正文 ⇒ **它怎么引用本方案**。

    ⚠⚠⚥ **三种形态必须分开**（⚠ 折成一种就是假读数）：
      ① `cites_plan_file`   —— 引了【文件名】⇒ ⇒ **现有守卫认得**
      ② `cites_plan_section` —— 引了【本方案真实存在的小节号】⇒ ⇒ **守卫认不得，⚠ 但它确实是方案产生的**
      ③ **两者都没引** ⇒ ⇒ **不可判**（⚠ 可能来自别处 ⇒ ⇒ **不许折成「不是方案产生的」**）
    """
    cites_file = bool(plan_basename) and plan_basename in body
    cited = sorted(set(SECTION_REF_RE.findall(body)) & plan_sections)
    if cites_file:
        shape = 'cites_plan_file'
    elif cited:
        shape = 'cites_plan_section_only'
    else:
        shape = 'cites_nothing'
    return {'cites_plan_file': cites_file, 'cites_plan_section': cited,
            'shape': shape}


def declared_ids_in_line(line, guard):
    """一行里被守卫认成【声明的编号】有哪些（⚠ **引守卫自己的正则**）。

    ⚠⚠⚥ **⚠ 为什么要有这个函数**：⚠ 「拿掉一条还绿吗」那个实验，
    ⚠ 必须能核对「**除了那一个编号，⚠ 声明行其余的编号一个都没动**」
    ⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 否则守卫会因为【别的原因】变红 ⇒ ⇒ ⇒ 那是假抓住**
    """
    ids = set(guard.ACTION_REF_RE.findall(line or ''))
    ids |= set(guard.ACTION_BARE_REF_RE.findall(line or ''))
    return ids


def _strip_id_from_line(line, guard, number):
    """把【编号】从一行里精确拿掉 ⇒ ⇒ **别的编号一个都不许动**。

    ⚠⚠⚥⚠▣ **⚠ 为什么不许用 `line.replace('#' + number, '')`** ——
    ⚠ 那是**前缀串味** ⇒ ⇒ `#7` 会把 `#75` 啃成 `#5` ⇒ ⇒
    ⚠ ⇒ ⇒ **⇒⇒⇒ 而那会让守卫因为【别的原因】变红 ⇒ ⇒ ⇒ 那是假抓住**
    ⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 所以必须按【守卫自己的正则】定位**（⚠ 引它，⚠ 不复制）
    ⚠ ⇒ ⇒ ⇒ **⇒⇒⇒⇒ 而且不许假设两种正则不重叠**（⚠ 逐处判重叠）
    """
    spans = []
    for match in guard.ACTION_REF_RE.finditer(line):
        if match.group(1) == number:
            spans.append(match.span())
    for match in guard.ACTION_BARE_REF_RE.finditer(line):
        if match.group(1) == number:
            spans.append(match.span())
    if not spans:
        return line, False
    spans.sort()
    merged = []
    for start, end in spans:
        if merged and start < merged[-1][1]:
            continue  # ⚠ 重叠 ⇒ 只取第一段（⚠ 不许重复删）
        merged.append((start, end))
    chars = list(line)
    for start, end in merged:
        for index in range(start, end):
            chars[index] = ''
    return ''.join(chars), True


def drop_from_declaration(plan_text, guard, number):
    """在内存里把【编号】从 §9 声明行里拿掉 ⇒ ⇒ **改后的文本**。

    ⚠⚠⚥ **⚠ 必须只动那一处** ⇒ ⇒ 否则守卫会因为【别的原因】变红
    ⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 而那个红会被误读成「守卫抓到了」⇒ ⇒ ⇒ 那是假抓住**
    ⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 所以改完要核对：除了那一个编号，⚠ 声明行的其余内容逐字未变**
    """
    section = guard.SECTION9_RE.search(plan_text or '')
    if section is None:
        return None
    lines = section.group(0).split('\n')
    out = []
    changed = False
    for line in lines:
        if guard.UA_DECL_RE.search(line):
            new_line, removed = _strip_id_from_line(line, guard, number)
            if removed:
                changed = True
                line = new_line
        out.append(line)
    if not changed:
        return None
    rebuilt = '\n'.join(out)
    head = plan_text[:section.start()]
    tail = plan_text[section.end():]
    return head + rebuilt + tail


def audit(root=ROOT, plan_doc=None, actions_doc=None, angle_count=None,
          now=None):
    """**覆盖面审计** ⇒ 读数。

    ⚠⚠⚥ **三态不许折**：⚠「读不到」≠「没有」≠「不是方案产生的」
    ⚠ ⇒ ⇒ 拿不到的一律 `None`（⚠ 空列表是【一个都没有】的断言，⚠ 不许用来装「不可判」）
    """
    guard = load_guard()
    plan_rel = plan_doc or guard.PLAN_DOC
    actions_rel = actions_doc or guard.ACTIONS_DOC
    plan_path = Path(root) / plan_rel
    actions_path = Path(root) / actions_rel
    plan_text, plan_status = _read(plan_path)
    ua_text, ua_status = _read(actions_path)
    out = {
        'plan': {'path': str(plan_path), 'read': plan_status},
        'actions': {'path': str(actions_path), 'read': ua_status},
    }
    if plan_text is None or ua_text is None:
        out['verdict'] = 'UNVERIFIABLE'
        out['detail'] = '读不到方案文档或 USER-ACTIONS ⇒ **不可判**（读不到 ≠ 0 ≠ 空）'
        out['provenance'] = provenance(now)
        return out

    plan_basename = os.path.basename(plan_rel)
    plan_sections = plan_section_numbers(plan_text)

    # ── 基线读数（⚠ **守卫自己算的**，⚠ 本判据不重算）
    if angle_count is None:
        base = guard.audit(str(root), plan_doc=plan_rel, actions_doc=actions_rel)
        baseline = base.get('action_page') or {}
        angle_count = len(base.get('angles') or [])
    else:
        baseline = guard.audit_action_page(plan_text, ua_text, plan_basename,
                                           angle_count)
    out['guard'] = {
        'verdict': baseline.get('verdict'),
        'detail': baseline.get('detail'),
        'declared_ids': list(baseline.get('declared_ids') or []),
        'missing': list(baseline.get('missing') or []),
        'plan_pending_ids': list(baseline.get('pending_plan_ids') or []),
        'angle_count': angle_count,
        # ⚠⚠⚥ **⚠ 把守卫自己的条目计数也带出来** ——
        # ⚠ ⇒ ⇒ **本判据数出来的条目数必须和它【逐字相同】**（⚠ 口径漂了就地看得见）
        'items_total': baseline.get('items_total'),
        'items_pending': baseline.get('items_pending'),
        'items_done': baseline.get('items_done'),
    }

    bodies = item_bodies(ua_text, guard)
    pending = [item for item in bodies if not item['done']]
    done = [item for item in bodies if item['done']]
    shapes = {}
    for item in bodies:
        shapes[item['id']] = citation_shape(item['body'], plan_basename,
                                            plan_sections)
    out['counts'] = {
        'items_total': len(bodies),
        'pending_total': len(pending),
        'done_total': len(done),
        'declared_total': len(out['guard']['declared_ids']),
        'guard_plan_pending_total': len(out['guard']['plan_pending_ids']),
    }

    # ── 覆盖面三分
    # ⚠⚠⚥ **⚠ 编号的排序用【守卫那把尺子】**（⚠ 引它，⚠ 不复制）
    #   ⇒ ⇒ 否则【同样一批编号】会排成【两种顺序】（⚠ `9b` 与 `75`）
    #   ⇒ ⇒ ⇒ 那「本判据的读数与守卫【逐字相等】」就变成一句【碰巧成立】的话
    order = guard._id_sort
    by_file = sorted((item['id'] for item in pending
                      if shapes[item['id']]['shape'] == 'cites_plan_file'),
                     key=order)
    by_section_only = sorted((item['id'] for item in pending
                              if shapes[item['id']]['shape']
                              == 'cites_plan_section_only'), key=order)
    by_nothing = sorted((item['id'] for item in pending
                          if shapes[item['id']]['shape'] == 'cites_nothing'),
                         key=order)
    out['coverage'] = {
        'pending_citing_plan_file': by_file,
        'pending_citing_plan_section_only': by_section_only,
        'pending_citing_nothing': by_nothing,
        'guard_covers_all_pending': (
            out['counts']['guard_plan_pending_total']
            == out['counts']['pending_total']),
        'pending_beyond_guard_claimed_scope': (
            out['counts']['pending_total']
            - out['counts']['guard_plan_pending_total']),
        # ⚠⚠⚥ **⚠ 最贴近用户的那一条**：§9 是**用户唯一会照着做的入口**
        # ⚠ ⇒ ⇒ **挂着的待办有多少条根本没列在上面**
        'pending_not_on_action_page': sorted(
            set(item['id'] for item in pending)
            - set(out['guard']['declared_ids']), key=order),
    }

    # ── 声明行上：受保护的 vs 不受保护的
    declared = set(out['guard']['declared_ids'])
    guard_plan_pending = set(out['guard']['plan_pending_ids'])
    out['declared'] = {
        'ids': out['guard']['declared_ids'],
        'protected': sorted(declared & guard_plan_pending, key=order),
        'unprotected': sorted(declared - guard_plan_pending, key=order),
    }

    # ── ⚠⚠⚥ 危害单独验：**拿掉一条，守卫还绿吗**
    # ⚠ **对照组必须同批跑** ⇒ ⇒ 任何【与编号无关】的红会同时出现在两组
    # ⇒ ⇒ ⇒ **⇒⇒⇒ 于是对比仍然成立**（⚠ 这就是排除「假抓住」的那一步）
    dropped = {'protected': [], 'unprotected': []}
    for group in ('protected', 'unprotected'):
        for number in out['declared'][group]:
            tampered = drop_from_declaration(plan_text, guard, number)
            if tampered is None:
                dropped[group].append({'id': number, 'verdict_after_drop': None,
                                       'dropped': False})
                continue
            result = guard.audit_action_page(tampered, ua_text, plan_basename,
                                             angle_count)
            dropped[group].append({
                'id': number,
                'verdict_after_drop': result.get('verdict'),
                'missing_after_drop': list(result.get('missing') or []),
                'dropped': True,
            })
    out['drop_experiment'] = {
        'protected': dropped['protected'],
        'unprotected': dropped['unprotected'],
        'drop_detected_for_all_protected': (
            all(item.get('verdict_after_drop') == 'DRIFTED'
                for item in dropped['protected']) if dropped['protected'] else None),
        'drop_undetected_for_all_unprotected': (
            all(item.get('verdict_after_drop') != 'DRIFTED'
                for item in dropped['unprotected'])
            if dropped['unprotected'] else None),
    }

    # ── 结论口径（⚠ 只产读数，⚠ 不判红）
    out['verdict'] = 'READ'
    out['detail'] = (
        '行动页声明 %d 个编号；守卫覆盖 %d 条待办；挂着 %d 条'
        '（⚠ 超出守卫覆盖面 %d 条）；声明行上不受漏项检查保护的 %d 个'
        % (out['counts']['declared_total'],
           out['counts']['guard_plan_pending_total'],
           out['counts']['pending_total'],
           out['coverage']['pending_beyond_guard_claimed_scope'],
           len(out['declared']['unprotected'])))
    out['provenance'] = provenance(now)
    return out


# ────────────────────────────────────────────────────────────── 渲染

def render(data):
    lines = []
    prov = data.get('provenance') or {}
    lines.append('=== 「行动页」的覆盖面审计 ===')
    lines.append('measured_from=%s  machine_id=%s  machine_node=%s' % (
        prov.get('measured_from'), prov.get('machine_id'), prov.get('machine_node')))
    if data.get('verdict') == 'UNVERIFIABLE':
        lines.append('⚠ %s' % data.get('detail'))
        return '\n'.join(lines)
    counts = data.get('counts') or {}
    lines.append('条目 %s（未完成 %s · 已完成 %s）· 声明行 %s 个编号 · 守卫覆盖 %s 条' % (
        counts.get('items_total'), counts.get('pending_total'),
        counts.get('done_total'), counts.get('declared_total'),
        counts.get('guard_plan_pending_total')))
    lines.append('')
    coverage = data.get('coverage') or {}
    lines.append('⚠ 超出守卫覆盖面的待办 = %s 条（守卫说 %s 条全部可达，⚠ 而挂着 %s 条）' % (
        coverage.get('pending_beyond_guard_claimed_scope'),
        counts.get('guard_plan_pending_total'), counts.get('pending_total')))
    lines.append('  引文件名（守卫认得）      = %s' % (
        coverage.get('pending_citing_plan_file'),))
    lines.append('  ⚠ 只引小节号（守卫认不得）= %s' % (
        coverage.get('pending_citing_plan_section_only'),))
    lines.append('  ⚠ 什么都没引（不可判）    = %s' % (
        coverage.get('pending_citing_nothing'),))
    lines.append('')
    lines.append('⚠ ⚠ 你的行动页（§9）上【没列】的待办 = %s 条：%s' % (
        len(coverage.get('pending_not_on_action_page') or []),
        coverage.get('pending_not_on_action_page')))
    lines.append('')
    declared = data.get('declared') or {}
    lines.append('声明行上：受保护 %s 个 · ⚠ 不受保护 %s 个' % (
        len(declared.get('protected') or []),
        declared.get('unprotected')))
    drop = data.get('drop_experiment') or {}
    lines.append('')
    lines.append('--- ⚠ 危害单独验：把它从声明行拿掉，守卫还绿吗 ---')
    lines.append('  受保护的（对照组）：拿掉后 %s' % (
        [(item['id'], item.get('verdict_after_drop'))
         for item in drop.get('protected') or []][:8],))
    lines.append('  ⚠ 不受保护的：拿掉后 %s' % (
        [(item['id'], item.get('verdict_after_drop'))
         for item in drop.get('unprotected') or []][:8],))
    lines.append('  ⇒ 受保护的全都抓到了 = %s' % drop.get('drop_detected_for_all_protected'))
    lines.append('  ⇒ 不受保护的一个都没被抓到 = %s' % (
        drop.get('drop_undetected_for_all_unprotected'),))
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
        description='「行动页」的覆盖面审计（只读 · §5.132）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--plan-doc', default=None,
                        help='⚠ 方案文档路径（⚠ 相对 root）')
    parser.add_argument('--actions-doc', default=None,
                        help='⚠ USER-ACTIONS 路径（⚠ 相对 root）')
    parser.add_argument('--angle-count', type=int, default=None,
                        help='⚠ 注入的角度个数（⚠ CI hermetic 用；⚠ 默认从守卫自己取）')
    parser.add_argument('--now', default=None, help='⚠ 测量时刻（ISO 8601）')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root, plan_doc=args.plan_doc,
                 actions_doc=args.actions_doc, angle_count=args.angle_count,
                 now=_parse_now(args.now))
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
