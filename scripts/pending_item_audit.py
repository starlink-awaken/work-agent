#!/usr/bin/env python3
"""**「待核清单」体检** —— 方案自己声明的「我没验的东西」，今天是什么状态（只读 · §5.139）

⚠⚠⚥⚠§ **这一波问的是【方案自己的欠账】—— ⚠ §10 那份「待核」清单**

⚠⚠⚥⚠§ **为什么问它** ——
  ⇒ ⇒ ⚠ **§10 自己写着：「待核（本方案不依赖，⚠ 但会影响数字）」**
  ⇒ ⇒ ⚠ **而这份清单从来没有任何判据在看**（⚠ `plan_coverage_probe` 只扫 §10 里的【旧断言残留】）
  ⇒ ⇒ ⚠ **更要紧的是：⚠ 其中几条的数已经被别处当事实用着** ⇒ ⇒ **那些声明站着一个待核的前提上**

⚠⚠⚥⚠§ **⚠ 三面必须分开报（⚠ 不许折成一个「合规 / 不合规」）**：
  ① **依赖面（`harm`）** —— ⚠ 待核项的数被声明面**当事实引用**（⚠ 那不是「违规」，⚠ 是「前提待核」）
  ② **缺口面（`gap`）** —— ⚠ **没有任何机器在核它**（⚠ 两级口径：⚠ 文件级「提到」· ⚠ **同一行「对象 ＋ 数」**）
  ③ **不可判（`unjudgeable`）** —— ⚠ 连「核什么」都定位不到 ⇒ ⇒ **不可判 ≠ 零**

⚠⚠⚥⚠§ **⚠ 三个口径纪律** ——
  ① **强指纹 / 弱指纹要分开** —— ⚠ **路径 · 哈希 · launchd label** ＝ 强指纹（⚠ 命中即可信）
     · ⚠ **「数量 + 单位」** ＝ 弱指纹（⚠ 长文档里会误命中 ⇒ ⇒ **只作线索，⚠ 不据此下判断**）
  ② **共现窗口** —— ⚠ **同一行**里同时出现【强指纹】与【该待核项的数量】⇒ ⇒ **才算「那个数被当事实用」**
  ③ **提到 ≠ 对应** —— ⚠ **文件级提及只报数**（⚠ 下界），⚠ **共现才是能用的信号**

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不判红**（⚠ 只产读数 ⇒ ⇒ **遵守「不再加门禁」**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）

用法：
    python3 scripts/pending_item_audit.py
    python3 scripts/pending_item_audit.py --json
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源

#: ⚠ **三态** —— ⚠ **不许有第四态**（⚠ 不可判不许折成「没破」）
DEPENDENT = 'DEPENDENT'      # 那个数在别处被当事实用
UNREFERENCED = 'UNREFERENCED'  # 有强指纹 · 但别处没有共现
UNJUDGEABLE = 'UNJUDGEABLE'    # 没有强指纹 ⇒ 弱指纹不足以判

#: ⚠ **§10 的「待核」段**（⚠ 口径写死在这儿 —— ⚠ 同名不同义是本仓的老病）
PENDING_LINE_RE = re.compile(
    r'^\*\*待核\*\*（本方案不依赖，但会影响数字）：(.*)$', re.M)
#: ⚠ **条目的分隔符**（⚠ 写死 —— ⚠ 变了形状就报「形状变了」）
ITEM_SEPARATOR = '；'

#: ⚠ **强指纹**：路径 · 哈希 · launchd label（⚠ 命中即可信）
STRONG_RE = re.compile(
    r'`([^`]+)`|\b([0-9a-f]{10,})\b|\b(com\.[A-Za-z0-9_.\-]+)')
#: ⚠ **弱指纹**：「数量 + 单位」（⚠ 长文档里会误命中 ⇒ ⇒ **只作线索**）
WEAK_RE = re.compile(
    r'\d+(?:\.\d+)?\s*\+?\s*(?:处|条|项|个|台|万|份|模型|GB|MB|T)(?![A-Za-z])')

#: ⚠ **桶的关键词表**（⚠ 写死 —— ⚠ 判据不许散落在别处）
BUCKET_KEYWORDS = {
    'D_self_unreadable': ('不可读', '不可判', '无法', '读不到'),
    'C_cross_repo_external': ('omo', 'home-agent', 'VPS', '云端', 'NAS', '外部'),
    'B_machine': ('~/', 'MBP', 'mini', 'launchd', 'release', '模型', '路由表',
                  '装', '三机'),
}

#: ⚠ **诚实限定词**（⚠ 引用处带上它 ⇒ ⇒ 那处不是把待核数当实测用）
CAVEAT_TERMS = ('台账', '声明', '计划', '预计', '未复测', '待核', '未实测',
                '未抽样', '不可读', '读不到', '登记', '追溯', '来自', '来源',
                '历史', '上轮', '旧', '声称', '记')


# ────────────────────────────────────────────── 取数（只读）

import plan_coverage_probe as _pcp  # noqa: E402  —— §5.35 那份（引它，不复制）
import self_limit_audit as _sla  # noqa: E402  —— §5.138 那份（引它，不复制）

#: ⚠ **行动页的相对路径**
ACTIONS_REL = os.path.join('tasks', 'USER-ACTIONS.md')


def parse_pending(text):
    """⚠ 从方案文档里取出 §10 的「待核」段 ⇒ ⇒ 条目列表。

    ⚠⚠⚥ **形状变了就报出来** —— ⚠ 段找不到 ⇒ ⇒ `block_found=False` ⇒ ⇒ **不可判 ≠ 没有待核项**。
    """
    out = {'block_found': False, 'items': [], 'raw': ''}
    if not text:
        return out
    m = PENDING_LINE_RE.search(text)
    if not m:
        return out
    out['block_found'] = True
    out['raw'] = m.group(1)
    out['items'] = [p.strip() for p in m.group(1).split(ITEM_SEPARATOR)
                     if p.strip()]
    return out


def plan_without_pending(text):
    """⚠ **方案文档里去掉待核段本身** —— ⚠ 否则每一条都会「命中自己」。"""
    if not text:
        return ''
    m = PENDING_LINE_RE.search(text)
    if not m:
        return text
    return text[:m.start()] + text[m.end():]


#: ⚠ **本审计自己的小节号**（⚠ 口径写死 —— ⚠ 见 `plan_without_self_reference`）
SELF_SECTION_NUM = '5.139'


def plan_without_self_reference(text):
    """⚠ **方案文档里去掉【本审计自己那一节】** —— ⚠ 否则本节写的每一处引文都会把自己算成「共现」。

    ⚠⚠⚥⚠§ **为什么必须剔** ——
      ⇒ ⇒ ⚠ **理由与「剔掉待核段自己」「把测试夹具从声明面剔掉」同款**：
      ⚠ **报告自己的引用 ≠ 有人在把那个数当事实用**
      ⇒ ⇒ ⚠ **不剔的后果**：⚠ 读数会随【本节的写法】变 ⇒ ⇒ **那不是读数，⚠ 是自指的回声**
      ⇒ ⇒ ⚠ **剔了的后果**：⚠ 读数与【本节写不写、怎么写】无关 ⇒ ⇒ **可复现**
    ⚠⚠⚥⚠§ **口径写死** —— ⚠ **只剔 `### 5.139` 那一节** ⇒ ⇒ **别的节一律不剔**
      ⇒ ⇒ ⚠ **下一节（`##` 或 `###`）算这一节的结束** ⇒ ⇒ **不会误剔到别处**
    ⚠⚠⚥ **找不到这一节 ⇒ ⇒ 原样返回**（⚠ 方案文档还没写这一节时也要能跑）
    """
    base = plan_without_pending(text)
    if not base:
        return base
    start_pat = r'^###\s+' + re.escape(SELF_SECTION_NUM) + r'\b'
    # ⚠⚠⚥ **结束标记必须【跳过自己那一行】** ⇒ ⇒ 用「换行 + 标题」
    #   （⚠ 若写成 `^#{2,3}\s` ⇒ ⇒ 它会匹配【自己那一行】⇒ ⇒ 切出空段）
    end_pat = r'\n#{2,3}\s'
    section = _pcp.slice_between(base, start_pat, end_pat)
    if not section:
        return base
    return base.replace(section, '', 1)


def extract_strong(text):
    """⚠ 强指纹：路径 · 哈希 · launchd label。"""
    out = []
    for m in STRONG_RE.finditer(text or ''):
        value = (m.group(1) or m.group(2) or m.group(3) or '').strip()
        if value and value not in out:
            out.append(value)
    return out


def extract_weak(text):
    """⚠ 弱指纹：「数量 + 单位」（⚠ 只作线索，⚠ 不据此下判断）。"""
    out = []
    for m in WEAK_RE.finditer(text or ''):
        value = m.group(0).strip()
        if value and value not in out:
            out.append(value)
    return out


def _repo_relative(value):
    """⚠ 这个强指纹**是不是仓内的一个相对路径**（⚠ `docs/x.md:10` ⇒ `docs/x.md`）。"""
    v = (value or '').strip()
    if not v or v.startswith(('~/', '/', 'http')):
        return None
    v = re.sub(r':\d+$', '', v)
    v = v.lstrip('./')
    return v or None


def classify_buckets(item_text, strong, repo_files):
    """⚠ 一个待核项落在哪几个桶（⚠ **可多值** —— ⚠ 一条待核项常跨两个桶）。

    ⚠⚠⚥ **桶 A 是【实证】的** —— ⚠ 它的路径型强指纹**在本仓真的存在**。
    ⚠⚠⚥ **其余桶是【词表】判的** —— ⚠ 口径写死，⚠ 不许散落。
    """
    buckets = []
    for key, words in BUCKET_KEYWORDS.items():
        if any(w in (item_text or '') for w in words):
            buckets.append(key)
    rels = [r for r in (_repo_relative(v) for v in strong) if r]
    if any(r in (repo_files or []) for r in rels):
        buckets.append('A_repo_judgeable')
    if strong and not buckets:
        # ⚠⚠⚥ **桶 F：指向一个【仓外的路径】，⚠ 但没写它在哪台机 / 哪个根下**
        #   ⇒ ⇒ **它连「在哪」都说不清** ⇒ ⇒ **这条待核项没法被核**
        buckets.append('F_unlocated')
    if not strong and not extract_weak(item_text):
        buckets.append('E_no_target')
    return buckets


# ────────────────────────────────────────────── 共现窗口（能用的信号）

def _scan_lines(surface, locator, text, strong, weak):
    """⚠ 逐行找【同一个对象 ＋ 同一个数】在同一行里的出现。"""
    out = []
    for idx, line in enumerate((text or '').split('\n'), 1):
        if not any(s in line for s in strong):
            continue
        if not any(w in line for w in weak):
            continue
        out.append({
            'surface': surface,
            'locator': locator,
            'line': idx,
            'excerpt': line.strip()[:200],
            'caveats': [c for c in CAVEAT_TERMS if c in line],
        })
    return out


def find_co_occurrences(surfaces, strong, weak):
    """⚠⚠⚥ **共现窗口** —— ⚠ **同一行**里同时出现【强指纹】与【该待核项的数量】。

    ⚠⚠⚥ **为什么这个口径能用** ——
      ⇒ ⇒ ⚠ **「同一行 ＋ 同一个对象 ＋ 同一个数」⇒ ⇒ 几乎不会是巧合**
      ⇒ ⇒ ⚠ **而只命中【数量】的那一行不算**（⚠ 长文档里「43 条」遍地都是 ⇒ ⇒ 那是假命中）
    ⇒ ⇒ ⚠ **弱指纹单独出现 ⇒ ⇒ 一律不下判断**
    """
    out = []
    if not strong or not weak:
        return out
    for name, payload in sorted(surfaces.items()):
        if isinstance(payload, dict):
            for locator, text in sorted(payload.items()):
                out.extend(_scan_lines(name, locator, text, strong, weak))
        else:
            out.extend(_scan_lines(name, name, payload, strong, weak))
    return out


def collect_surfaces(root):
    """⚠ **两个面要分开**（⚠ 只读）：⚠ **声明面** ＋ **判据面**。

    ⚠⚠⚥⚠§ **为什么必须分开** ——
      ⇒ ⇒ ⚠ **判据面里有【测试夹具】**（⚠ 夹具里会抄下待核项的原句）
      ⇒ ⇒ ⚠ **⇒ 要是把判据面也算进「声明面」⇒ ⇒ 夹具文本会把自己算成「被当事实用」**
      ⇒ ⇒ ⚠ **⇒ 那是假命中**（⚠ 形态 ≠ 危害）
    """
    base = Path(root)
    declaration = {
        'actions': _sla.read_text(str(base / ACTIONS_REL)),
        'agents': _sla.read_text(str(base / 'AGENTS.md')),
    }
    code = {}
    for sub in ('scripts', 'tests'):
        folder = base / sub
        if not folder.is_dir():
            continue
        for rel in _sla.list_repo_files(folder):
            if not rel.endswith('.py'):
                continue
            text = _sla.read_text(str(folder / rel))
            if text is None:
                continue
            code[sub + '/' + rel] = text
    return {'declaration': declaration, 'code': code}


# ────────────────────────────────────────────── 体检主体

def audit(text, repo_files=None, actions_text=None, agents_text=None,
          code_texts=None):
    """⚠⚠⚥⚠§ **待核清单体检** —— ⚠ **只产读数、不判红**（⚠ 遵守「不再加门禁」）。

    ⚠⚠⚥ **hermetic** —— ⚠ `repo_files` / `actions_text` / `code_texts` **都可注入**
    ⇒ ⇒ ⚠ **夹具自带假方案文档 ＋ 假行动页 ＋ 假源码** ⇒ ⇒ **不读真仓**。
    ⚠⚠⚥ **读不到 ≠ 干净** —— ⚠ 方案文档或待核段读不到 ⇒ ⇒ **不判红**。
    """
    out = {
        'readable': bool(text),
        'pending': {},
        'items': [],
        'buckets': {},
        'scale': {},
        'harm': {},
        'gap': {},
        'unjudgeable': {},
        'verdict': 'UNREADABLE',
        'detail': '',
    }
    if not text:
        out['detail'] = '⚠ **方案文档读不到** ⇒ ⇒ **不可判 ≠ 没有待核项**'
        return out
    pending = parse_pending(text)
    out['pending'] = {
        'block_found': pending['block_found'],
        'items_total': len(pending['items']),
        'separator': ITEM_SEPARATOR,
        'self_section_excluded': ('### %s' % SELF_SECTION_NUM) in (text or ''),
    }
    if not pending['block_found']:
        out['detail'] = ('⚠ **§10 的「待核」段读不到** ⇒ ⇒ '
                         '**不可判 ≠ 没有待核项**')
        return out
    if repo_files is None:
        repo_files = _sla.list_repo_files(ROOT)
    surfaces = {'plan': plan_without_self_reference(text)}
    if actions_text is not None:
        surfaces['actions'] = actions_text
    if agents_text is not None:
        surfaces['agents'] = agents_text

    items = []
    for idx, raw in enumerate(pending['items'], 1):
        strong = extract_strong(raw)
        weak = extract_weak(raw)
        buckets = classify_buckets(raw, strong, repo_files)
        co = find_co_occurrences(surfaces, strong, weak)
        code_co = find_co_occurrences({'code': code_texts or {}}, strong, weak)
        # ⚠⚠⚥⚠§ **代码面里的共现也要按【生产脚本 / 测试夹具】分开**（⚠ 同款口径 ⇒ §5.138）
        #   ⇒ ⇒ ⚠ **夹具里抄下了待核项的原句** ⇒ ⇒ **它会把自己算成「有人在核」**
        #   ⇒ ⇒ ⚠ **那是假命中**（⚠ 形态 ≠ 危害）
        code_co_scripts = [c for c in code_co
                           if c['locator'].startswith('scripts/')]
        code_co_tests = [c for c in code_co
                         if c['locator'].startswith('tests/')]
        mentioned = sorted(
            f for f, s in (code_texts or {}).items()
            if any(x in s for x in strong))
        # ⚠⚠⚥⚠§ **生产脚本 与 测试夹具 必须分开** ——
        #   ⇒ ⇒ ⚠ **测试里提到那个对象** ＝ **夹具形状断言**（⚠ 那是「夹具长这样」）
        #   ⇒ ⇒ ⚠ **不是一道在核这件事的闸**（⚠ 与 §5.138 那个口径同款）
        mentioned_scripts = [f for f in mentioned if f.startswith('scripts/')]
        mentioned_tests = [f for f in mentioned if f.startswith('tests/')]
        if not strong:
            state = UNJUDGEABLE
        elif co:
            state = DEPENDENT
        else:
            state = UNREFERENCED
        items.append({
            'index': idx,
            'text': raw,
            'strong_targets': strong,
            'weak_targets': weak,
            'buckets': buckets,
            'state': state,
            'co_occurrences': co,
            'mentioned_in_code': mentioned,
            'mentioned_in_scripts': mentioned_scripts,
            'mentioned_in_tests': mentioned_tests,
            'code_co_occurrences': code_co,
            'code_co_occurrences_scripts': code_co_scripts,
            'code_co_occurrences_tests': code_co_tests,
        })
    out['items'] = items

    buckets = {}
    for item in items:
        for b in item['buckets']:
            buckets[b] = buckets.get(b, 0) + 1
    out['buckets'] = buckets

    dependent = [i for i in items if i['state'] == DEPENDENT]
    unreferenced = [i for i in items if i['state'] == UNREFERENCED]
    unjudgeable = [i for i in items if i['state'] == UNJUDGEABLE]
    without_caveat = [i for i in dependent
                      if any(not c['caveats'] for c in i['co_occurrences'])]
    out['scale'] = {
        'items_total': len(items),
        'with_strong_target': len([i for i in items if i['strong_targets']]),
        'weak_only': len([i for i in items
                          if not i['strong_targets'] and i['weak_targets']]),
        'judgeable': len(dependent) + len(unreferenced),
        'unjudgeable': len(unjudgeable),
        'note': '⚠ **规模面** ＝ 有几条 / 分几个桶；⚠ **危害面** ＝ 有几条的数'
                '被当事实用 ⇒ ⇒ **两者不许折成一个数**',
    }
    out['harm'] = {
        'dependent': len(dependent),
        'rows': [i['index'] for i in dependent],
        'without_caveat': len(without_caveat),
        'without_caveat_rows': [i['index'] for i in without_caveat],
        'note': '⚠⚠⚥ **「待核的数被当事实用」不是「违规」** —— ⚠ 是**那些声明站着一个'
                '待核的前提上**；⚠ 而引用处**带没带诚实限定词**（⚠ 台账 / 待核 / 未复测）'
                '是**另一问**',
    }
    code_readable = code_texts is not None
    unwatched = [i for i in unreferenced
                 if code_readable and not i['mentioned_in_scripts']]
    # ⚠⚠⚥⚠§ **「在核面」** —— ⚠ **比「文件级提到」更窄的一级**
    #   ⇒ ⇒ ⚠ **只认生产脚本里【同一行 · 同一个对象 ＋ 同一个数】的共现**
    #   ⇒ ⇒ ⚠ **夹具里的共现不算**（⚠ 那是形状断言，⚠ 不是闸）
    watched = [i for i in items if i['code_co_occurrences_scripts']]
    out['gap'] = {
        'code_surface_readable': code_readable,
        'unwatched': len(unwatched) if code_readable else None,
        'rows': ([i['index'] for i in unwatched]
                 if code_readable else None),
        'watched_by_number': len(watched) if code_readable else None,
        'watched_by_number_rows': ([i['index'] for i in watched]
                             if code_readable else None),
        'note': '⚠ **缺口面** ＝ 有强指纹（⇒ 能核）· ⚠ 但**生产脚本里没有任何一处'
                '提到它** ⇒ ⇒ **没有机器在核它**；⚠ ⚠ **测试夹具里的提及不算**'
                '（⚠ 那是形状断言，⚠ 不是闸）；⚠ ⚠ **读不到源码 ⇒ ⇒ 不可判 ≠ 零**；'
                '⚠ ⚠ **「在核面」是更窄的一级**（⚠ 只认生产脚本里【同一行 · 同一个对象 ＋ 同一个数】）'
                '⇒ ⇒ **「提到」≠「在核」**',
    }
    out['unjudgeable'] = {
        'count': len(unjudgeable),
        'rows': [i['index'] for i in unjudgeable],
        'reason': '⚠ **没有强指纹**（⚠ 只有「数量 + 单位」这种弱指纹）⇒ ⇒ '
                  '弱指纹在长文档里会误命中 ⇒ ⇒ **不可判 ≠ 没被引用**',
    }
    if dependent:
        out['verdict'] = 'DEPENDENT_FOUND'
    elif unjudgeable:
        out['verdict'] = 'PARTLY_JUDGEABLE'
    else:
        out['verdict'] = 'NONE_FOUND'
    out['detail'] = (
        '⚠ **§10 待核清单 %d 条**：⚠ **有强指纹 %d 条** · ⚠ **只有弱指纹 %d 条**'
        '（⇒ ⇒ **不可判**）\n'
        '⚠ **依赖面**：⚠ **%d 条**的数在声明面被当事实用（⚠ 其中 **%d 条**那处'
        '**没有诚实限定词**）\n'
        '⚠ **缺口面**：⚠ **%s** 条没有任何机器在核（⚠ 判据源码面%s）\n'
        '⚠ **在核面**：⚠ **%s** 条在生产脚本里有「对象 ＋ 同一个数」的共现'
        % (len(items), out['scale']['with_strong_target'],
           out['scale']['weak_only'], len(dependent), len(without_caveat),
           (str(len(unwatched)) if code_readable else '不可判'),
           '可读' if code_readable else '**读不到 ⇒ 不可判**',
           (str(len(watched)) if code_readable else '不可判')))
    return out


# ────────────────────────────────────────────── 人读的一份

def render(out):
    """⚠ **人读的一份** —— ⚠ **三面分开**（⚠ 不许折成一个数）。"""
    lines = []
    lines.append('⚠ **「待核清单」体检**（§5.139 · 只读 · 不判红）')
    if not out.get('readable') or not out.get('pending', {}).get('block_found'):
        lines.append('  ⚠ %s' % out.get('detail', '方案文档读不到'))
        return '\n'.join(lines)
    scale, harm, gap = out['scale'], out['harm'], out['gap']
    lines.append('  · §10 待核清单：**%d 条**（⚠ 有强指纹 **%d** · ⚠ 只有弱指纹 **%d**'
                 ' ⇒ ⇒ **不可判**）'
                 % (scale['items_total'], scale['with_strong_target'],
                    scale['weak_only']))
    lines.append('  · **依赖面**：**%d 条**的数在声明面被当事实用（⚠ 其中 **%d 条**'
                 '那处没有诚实限定词）'
                 % (harm['dependent'], harm['without_caveat']))
    lines.append('  · **缺口面**：**%s** 条没有任何机器在核（⚠ 判据源码面%s）'
                 % (gap['unwatched'] if gap['code_surface_readable'] else '不可判',
                    '可读' if gap['code_surface_readable'] else '**读不到**'))
    lines.append('  · **在核面**：⚠ **%s** 条在生产脚本里有「对象 ＋ 同一个数」的共现'
                 '（⚠ 这比「文件级提到」更窄 ⇒ ⇒ **「提到」≠「在核」**）'
                 % (gap['watched_by_number'] if gap['code_surface_readable']
                    else '不可判'))
    lines.append('')
    lines.append('逐条（⚠ `状态`：⚠ `DEPENDENT` ＝ 那个数被当事实用）：')
    for item in out['items']:
        lines.append('  %2d. [%s] %s'
                     % (item['index'], item['state'], item['text'][:90]))
        if item['strong_targets']:
            lines.append('      · 强指纹：%s' % '、'.join(item['strong_targets']))
        if item['weak_targets']:
            lines.append('      · 弱指纹（⚠ 只作线索）：%s'
                         % '、'.join(item['weak_targets']))
        if item['buckets']:
            lines.append('      · 桶：%s' % '、'.join(item['buckets']))
        for co in item['co_occurrences'][:3]:
            lines.append('      · 共现 %s:%d%s'
                         % (co['locator'], co['line'],
                            ('（⚠ 诚实限定：%s）' % '、'.join(co['caveats']))
                            if co['caveats'] else '（⚠ **那处没有诚实限定**）'))
            lines.append('        %s' % co['excerpt'][:150])
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='「待核清单」体检（只读 · 不判红 · 不加门禁面）')
    ap.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    ap.add_argument('--plan', default=None, help='方案文档路径（默认取仓内那一份）')
    ap.add_argument('--now', default=None, help='测量时刻（ISO 8601 · 可注入）')
    ap.add_argument('--json', action='store_true', help='出 JSON')
    args = ap.parse_args(argv)

    root = Path(args.root)
    plan = Path(args.plan) if args.plan else root / _pcp.PLAN_DOC
    text = _sla.read_text(str(plan))
    surfaces = collect_surfaces(root)
    out = audit(text,
                repo_files=_sla.list_repo_files(root),
                actions_text=surfaces['declaration']['actions'],
                agents_text=surfaces['declaration']['agents'],
                code_texts=surfaces['code'])
    out['plan_path'] = str(plan)
    out['provenance'] = provenance(now=args.now)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(out))
        print('')
        print('出处：%s' % json.dumps(out['provenance'], ensure_ascii=False,
                                     sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
