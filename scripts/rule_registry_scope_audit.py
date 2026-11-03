#!/usr/bin/env python3
"""**「推广规则登记面」体检** —— 这条机制自己有多少条、那几个口径、谁在看着它（只读 · §5.137）

⚠⚠⚥⚠§ **这一波问的是【方案自己的治理机制】—— ⚠「推广规则」这条机制自己**

⚠⚠⚥⚠§ **为什么问它** ——
  ⇒ ⇒ ⚠ **§4.9 的治理原则是「把『增加规则』换成『减少通道』」**
  ⇒ ⇒ ⚠ **而「推广规则」这条机制本身，⚠ 它的体量从来没被量过**
  ⇒ ⇒ ⚠ **更要紧的是：⚠ 仓里对它有【两个不同的口径】，⚠ 而对外发布的是【窄的那个】**

⚠⚠⚥⚠§ **⚠ 两个口径（§5.103 vs §5.112）—— ⚠ 不是同一个东西**
  ⇒ ⇒ **§5.103「定义点」口径**（`_pcp.RULE_DEF_RE`）＝ **规则号独占行首且后接冒号**
  ⇒ ⇒ **§5.112「带标题的号」口径** ＝ **任何一处带着标题的规则号出现**
  ⇒ ⇒ ⚠ **⇒ 后者严格包含前者 ⇒ ⇒ ⇒ 差值 = 【逃逸号】**（⚠ 定义点体检看不见的那些）

⚠⚠⚥⚠§ **⚠ 规模 ≠ 危害**（推广规则第三百四十四版）——
  ⇒ ⇒ **规模面**（`scale`）：口径差 · 逃逸号 · 号空间空洞
  ⇒ ⇒ **危害面**（`harm`）：**一个号讲了两遍**（⚠ 标题逐字一致的两次出现）
  ⇒ ⇒ ⚠ **两者必须分开报，⚠ 不许折成一个数**

⚠⚠⚥⚠§ **⚠ 同号两说 ≠ 同号同话** ——
  ⇒ ⇒ **「同号两说」**＝ 一个号 · 标题逐字不一致（⚠ §5.112 那层体检管这个 ⇒ ⇒ **引它，不复制**）
  ⇒ ⇒ **「同号同话」**＝ 一个号 · 出现两次 · 标题逐字一致（⚠ **两层体检都看不见它**）
  ⇒ ⇒ ⚠ **⇒ 「按号找节」同样找不到唯一的那一条**

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不判红**（⚠ 只产读数 ⇒ ⇒ **遵守「不再加门禁」**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）

用法：
    python3 scripts/rule_registry_scope_audit.py
    python3 scripts/rule_registry_scope_audit.py --json
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import plan_coverage_probe as _pcp  # noqa: E402  —— §5.103/§5.112 那份（引它，不复制）
from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源

#: ⚠ **口径名写死在这儿**（⚠ 不许散落在别处 —— ⚠ 同名不同义是本仓的老病）
CALIBER_CANON = 'canon_definition'      # §5.103「定义点」口径
CALIBER_TITLED_NUMBER = 'titled_number'  # §5.112「带标题的号」口径
CALIBER_TITLED_OCCURRENCE = 'titled_occurrence'  # 带标题的出现次数

#: ⚠ **对外发布面**（⚠ §5.103 的复跑结果那一行）—— ⚠ 「推广规则定义点 N」
PUBLISHED_DEF_COUNT_RE = re.compile(r'推广规则定义点\s*\**\s*(\d+)')
#: ⚠ **同一行里的另一个数**（⚠ 「章节号 N 个」）—— ⚠ 用来测【那一行是不是已经腐了】
PUBLISHED_SECTION_COUNT_RE = re.compile(r'章节号\s*\**\s*(\d+)')


# ────────────────────────────────────────────────────── 取数（引它，不复制）

def canon_definition_numbers(text):
    """⚠ **§5.103 口径的「定义点」号集合** —— ⚠ 引 `RULE_DEF_RE`（唯一实现），不复制。

    ⚠⚠⚥ **口径写死**：⚠ **规则号独占行首 + 后接冒号** ⇒ ⇒ **行内形态不算**。
    ⚠⚠⚥ **⚠ 号按【整数】归并**（⚠ §5.103 那份按中文字符串分桶 ⇒ 两者今天等价
    ⇒ ⇒ 因为文档里没有阿拉伯数字形态的规则号 ⇒ ⇒ ⚠ 但【口径】必须写死）。
    """
    out = {}
    for idx, line in enumerate(text.split('\n'), 1):
        m = _pcp.RULE_DEF_RE.match(line)
        if m:
            out.setdefault(_pcp.rule_cn_to_int(m.group(1)), []).append(idx)
    return out


def rule_occurrences(text):
    """⚠ **每一次「推广规则第X版」出现** ⇒ ⇒ `(number, kind, line, title)`。

    ⚠⚠⚥ **⚠ 引 §5.112 那份的 `_rule_extract_title`**（⚠ 它是唯一实现 ⇒ ⇒ **不复制**）。
    ⚠⚠⚥ **⚠ 它是私有名**（⚠ 仓里没有公开入口）⇒ ⇒ ⚠ **引它比复制它安全** ——
    ⚠ **复制一份 ⇒ 哪天 §5.112 改了形状 ⇒ 这份就静默分叉**（⚠ 假绿）。
    """
    out = []
    lines = text.split('\n')
    for idx, line in enumerate(lines, 1):
        nxt = lines[idx] if idx < len(lines) else ''
        for m in _pcp.RULE_REF_RE.finditer(line):
            kind, title = _pcp._rule_extract_title(line, m, nxt)
            out.append({
                'number': _pcp.rule_cn_to_int(m.group(1)),
                'kind': kind,
                'line': idx,
                'title': title,
            })
    return out


def published_faces(text):
    """⚠ **对外发布面** —— ⚠ 文档里把「推广规则定义点 N 个」写出来的地方。

    ⚠⚠⚥ **⚠ 「发布面」只认【表格行】**（⚠ `| ... |` 开头）⇒ ⇒
    ⚠ **散文里引用那个数（⚠ 那是【引用】不是【声明】）不算发布面**
    ⇒ ⇒ ⚠ **否则会把「§5.112 引用 §5.103 的读数」误当成一个声明面**。
    """
    out = []
    for idx, line in enumerate(text.split('\n'), 1):
        m = PUBLISHED_DEF_COUNT_RE.search(line)
        if not m:
            continue
        sec = PUBLISHED_SECTION_COUNT_RE.search(line)
        out.append({
            'line': idx,
            'declared': int(m.group(1)),
            'is_table_row': line.lstrip().startswith('|'),
            'declared_section_count': int(sec.group(1)) if sec else None,
        })
    return out


# ────────────────────────────────────────────────────── 体检

def audit(text):
    """⚠⚠⚥⚠§ **登记面体检** —— ⚠ **只产读数、不判红**（⚠ 遵守「不再加门禁」）。

    ⚠⚠⚥ **⚠ 读不到 ≠ 干净** —— ⚠ 文本读不到 ⇒ `readable=False` ⇒ **不判红**。
    """
    out = {
        'readable': bool(text),
        'calibers': {},
        'scale': {},
        'harm': {},
        'published': {},
        'verdict': 'UNREADABLE',
        'detail': '',
    }
    if not text:
        out['detail'] = '⚠ **方案文档读不到** ⇒ ⇒ **不可判 ≠ 没有洞**'
        return out

    canon = canon_definition_numbers(text)
    occ = rule_occurrences(text)
    lines = text.split('\n')

    # ── 口径（三个，写死）──
    titled = {}
    for item in occ:
        if item['kind'] in ('canon', 'inline', 'plain') and item['title']:
            titled.setdefault(item['number'], []).append(item)
    out['calibers'] = {
        CALIBER_CANON: len(canon),
        CALIBER_TITLED_NUMBER: len(titled),
        CALIBER_TITLED_OCCURRENCE: sum(len(v) for v in titled.values()),
    }

    # ── 规模面：体检覆盖面 + 号空间空洞 ──
    escaped = sorted(set(titled) - set(canon))
    escaped_list = []
    for num in escaped:
        items = titled[num]
        first = items[0]
        escaped_list.append({
            'number': num,
            'kind': first['kind'],
            'line': first['line'],
            'title': first['title'][:60],
        })
    total_numbers = len(titled)
    checked_numbers = len(set(canon) & set(titled))
    out['scale'] = {
        'caliber_gap': total_numbers - len(canon),
        'checked_numbers': checked_numbers,
        'total_numbers': total_numbers,
        'escaped_numbers': len(escaped),
        'escaped_list': escaped_list,
        'coverage_ratio': (float(checked_numbers) / total_numbers) if total_numbers else 0.0,
    }

    # ── 危害面：一个号讲了两遍（标题逐字一致）──
    same_title = []
    for num in sorted(titled):
        items = titled[num]
        if len(items) < 2:
            continue
        norms = []
        for item in items:
            norm = _pcp._rule_normalize_title(item['title'])
            if norm not in norms:
                norms.append(norm)
        if len(norms) == 1:
            same_title.append({
                'number': num,
                'title': items[0]['title'][:80],
                'lines': [i['line'] for i in items],
                'kinds': [i['kind'] for i in items],
            })
    out['harm'] = {
        'same_number_same_title_count': len(same_title),
        'same_number_same_title_list': same_title,
        'same_number_different_title_count': len(
            _pcp.audit_rule_registry(text).get('rule_title_conflicts') or []),
    }

    # ── 号空间空洞：带「推广规则」前缀、却从没被提过的号 ──
    mentioned = set()
    for item in occ:
        mentioned.add(item['number'])
    holes = []
    if mentioned:
        lo, hi = min(mentioned), max(mentioned)
        holes = [n for n in range(lo, hi + 1) if n not in mentioned]
    out['scale']['number_space_holes'] = len(holes)
    out['scale']['number_space_hole_list'] = holes
    out['scale']['number_space_min'] = min(mentioned) if mentioned else None
    out['scale']['number_space_max'] = max(mentioned) if mentioned else None

    # ── 对外发布面 vs 实测：⚠ 那一行还是真的吗？──
    faces = published_faces(text)
    decl = [f for f in faces if f['is_table_row']]
    live_canon = len(canon)
    live_section = _pcp.audit_structure(text).get('section_count')
    live_section = live_section if isinstance(live_section, int) else 0
    stale_sections = []
    for f in decl:
        if f['declared_section_count'] is None:
            continue
        if f['declared_section_count'] != live_section:
            stale_sections.append({
                'line': f['line'],
                'declared': f['declared_section_count'],
                'live': live_section,
            })
    out['published'] = {
        'faces': faces,
        'declaration_faces': len(decl),
        'declared_definition_count': decl[0]['declared'] if decl else None,
        'live_definition_count': live_canon,
        'declaration_matches_live': (
            bool(decl) and decl[0]['declared'] == live_canon),
        'live_section_count': live_section,
        'stale_section_counts': stale_sections,
    }

    out['verdict'] = 'MEASURED'
    out['detail'] = (
        '\u26a0 **\u5b9a\u4e49\u70b9 %d \u00b7 \u5e26\u6807\u9898\u7684\u53f7 %d \u00b7 \u51fa\u73b0 %d**'
        '\u26a0 **\u9003\u9038\u53f7 %d \u00b7 \u8986\u76d6\u7387 %.1f%%**'
        '\u26a0 **\u540c\u53f7\u540c\u8bdd %d \u00b7 \u53f7\u7a7a\u95f4\u7a7a\u6d1e %d**'
        % (out['calibers'][CALIBER_CANON],
           out['calibers'][CALIBER_TITLED_NUMBER],
           out['calibers'][CALIBER_TITLED_OCCURRENCE],
           out['scale']['escaped_numbers'],
           out['scale']['coverage_ratio'] * 100.0,
           out['harm']['same_number_same_title_count'],
           out['scale']['number_space_holes']))
    return out


# ────────────────────────────────────────────────────── 渲染

def render(data):
    """⚠ **人读的形状** —— ⚠ **规模面与危害面分开列**（⚠ 不许折成一个数）。"""
    if not data.get('readable'):
        return '推广规则登记面体检（§5.137）: %s' % (data.get('detail') or '')
    cal = data['calibers']
    sc = data['scale']
    hm = data['harm']
    pb = data['published']
    lines = []
    lines.append('推广规则登记面体检（§5.137 · 只读 · 不判红）')
    lines.append('  ⚠ **三个口径**：定义点 **%d** · 带标题的号 **%d** · 带标题的出现 **%d**'
                 % (cal[CALIBER_CANON], cal[CALIBER_TITLED_NUMBER],
                    cal[CALIBER_TITLED_OCCURRENCE]))
    lines.append('')
    lines.append('--- ⚠ 规模面（⚠ 「有多少」≠「坏在哪」）---')
    lines.append('  体检覆盖 **%d / %d** 个号（%.1f%%）· 逃逸号 **%d** 个'
                 % (sc['checked_numbers'], sc['total_numbers'],
                    sc['coverage_ratio'] * 100.0, sc['escaped_numbers']))
    lines.append('  号空间空洞 **%d** 个（号 %s – %s）'
                 % (sc['number_space_holes'], sc['number_space_min'],
                    sc['number_space_max']))
    lines.append('')
    lines.append('--- ⚠ 危害面（⚠ 「坏在哪」）---')
    lines.append('  同号同话（一个号讲了两遍）: **%d** 个'
                 % hm['same_number_same_title_count'])
    for item in hm['same_number_same_title_list'][:5]:
        lines.append('    ⚠⚠⚥ **推广规则第 %s 版** 出现 %d 次（行 %s）⇒ ⇒ **「按号找节」找不到唯一那一条**'
                     % (item['number'], len(item['lines']), item['lines']))
        lines.append('         · %s' % item['title'])
    lines.append('  同号两说（标题逐字不一致）: **%d** 个（⚠ §5.112 那层体检管这个）'
                 % hm['same_number_different_title_count'])
    lines.append('')
    lines.append('--- ⚠ 对外发布面 vs 实测（⚠ 那一行还是真的吗）---')
    lines.append('  声明面 **%d** 处 · 声明「推广规则定义点 %s」· 实测定义点 **%d** ⇒ ⇒ **%s**'
                 % (pb['declaration_faces'], pb['declared_definition_count'],
                    pb['live_definition_count'],
                    '对得上' if pb['declaration_matches_live'] else '⚠ 对不上'))
    for item in pb['stale_section_counts']:
        lines.append('    ⚠⚠⚥ **同一行的另一个数已经腐了**：章节号声明 **%d** · 实测 **%d**（行 %s）'
                     % (item['declared'], item['live'], item['line']))
    return '\n'.join(lines)


# ────────────────────────────────────────────────────── 入口

def with_provenance(data, now=None):
    """⚠⚠⚥⚠§ **把出处放进【`provenance` 块】** —— ⚠ **唯一实现**（⚠ 不许别处再拼一次形状）。

    ⚠⚠⚥⚠§ **⚠ §5.177：为什么不许平铺** ——
      ⚠ 真机实测（§5.173 抓到的 · §5.177 复测确认）：⚠ 全仓读数里 **397** 条用块形状
      ⚠ ⚠ **只有 `rule_registry_scope_audit` 一家把出处平铺在顶层**
      ⚠ ⇒ ⇒ 登记是【**精确路径**匹配】⇒ ⇒ `provenance.python_version_raw`
      ⚠ **盖不住**平铺的那条 ⇒ ⇒ 那一条读数会被算成「真变化」
      ⚠ ⇒ ⇒ **⇒ 形状统一（#128②）**

    ⚠⚠⚥⚠§ **⚠ 「唯一实现不许复制」** ——
      ⚠ 合同测试以前**自己拼了一遍平铺形状** ⇒ ⇒ **那是在照抄那个 bug**
      ⇒ ⇒ **⇒ 形状收进这一份** ⇒ ⇒ 测试与生产引同一份 ⇒ ⇒ **改一处就够**
    """
    out = dict(data)
    out['provenance'] = provenance(now)
    return out


def _read_plan(root):
    """⚠ **读方案文档** —— ⚠ 路径引 §5.103 那份（`_pcp.PLAN_DOC`）⇒ ⇒ **不复制路径**。

    ⚠⚠⚥ **⚠ 读不到 ≠ 干净** —— ⚠ 读不到 ⇒ `readable=False` ⇒ ⇒ **不判红**。
    """
    path = os.path.join(root, _pcp.PLAN_DOC)
    try:
        with io.open(path, encoding='utf-8') as fh:
            return fh.read()
    except (IOError, OSError, UnicodeDecodeError):
        return ''


def _parse_now(text):
    if not text:
        return None
    value = text.strip()
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    try:
        import datetime as _dt
        return _dt.datetime.fromisoformat(value)
    except ValueError:
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「推广规则登记面」体检（只读 · §5.137）')
    parser.add_argument('--root', default=str(ROOT),
                        help='⚠ 仓根（⚠ 可注入 ⇒ 夹具可测）')
    parser.add_argument('--now', default=None, help='⚠ 测量时刻（ISO 8601）')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    text = _read_plan(args.root)
    data = with_provenance(audit(text), _parse_now(args.now))
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
