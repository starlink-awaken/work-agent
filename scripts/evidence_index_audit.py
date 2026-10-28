#!/usr/bin/env python3
"""**「证据索引」体检** —— §11 那张表的「出处」还指得到吗（只读 · §5.140）

⚠⚠⚥⚠§ **这一波问的是【方案自己开的凭证】—— ⚠ §11「证据索引」**

⚠⚠⚥⚠§ **为什么问它** ——
  ⇒ ⇒ ⚠ **§11 是全方案唯一一处「我已验证的东西，⚠ 它的出处在这儿」的清单**
  ⇒ ⇒ ⚠ **而这张表有 200 多行，⚠ 从来没有任何判据看过它**
  ⇒ ⇒ ⚠ **守卫那份「引用核对」只核 `AGENTS.md`**（⚠ 而且只认平铺的 `scripts/*.py` / `tests/*.py`）
  ⇒ ⇒ ⚠ **⇒ ⇒ 「证据索引」今天兑现了吗 —— 没人量过**

⚠⚠⚥⚠§ **⚠ 一个索引有两种指法，⚠ 两样都没有的行 ⇒ ⇒ 那一行无处可查**：
  ① **节号指路**（`§5.41` ⇒ ⇒ 方案里那一节）
  ② **路径指路**（`config/schema.py` ⇒ ⇒ 那个文件）

⚠⚠⚥⚠§ **三个面必须分开报（⚠ 不许折成一个「合不合格」）**：
  ① **规模面（`scale`）** —— ⚠ 有多少行 · 两样指法各覆盖多少
  ② **危害面（`harm`）** —— ⚠ **按字面打不开**的行（⚠ 首段与本仓顶层同名 · ⚠ 但本仓没有）
     ⇒ ⇒ ⚠ **而本仓判不出成因**（⚠ 跨仓的裸路径 · ⚠ 还是本仓里已经没了）⇒ ⇒ **不可判 ≠ 坏了**
  ③ **不可判面（`unjudgeable`）** —— ⚠ 机器指不到它的出处 ⇒ ⇒ **本仓复核不了**
     ⇒ ⇒ ⚠ **但「定位得到」≠「复核得了」**（⚠ 出处在别的仓 / 在机器上 · ⚠ 人照样找得到）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不判红**（⚠ 只产读数 ⇒ ⇒ **遵守「不再加门禁」**）⇒ ⇒ CI 上的真闸是合同测试
⚠ **不加 `--fail-on-*`**（⚠ ⇒ ⇒ **门禁面仍 41**）

用法：
    python3 scripts/evidence_index_audit.py
    python3 scripts/evidence_index_audit.py --json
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

#: ⚠ **§11 的标题**（⚠ 口径写死在这儿 —— ⚠ 同名不同义是本仓的老病）
INDEX_HEADING = '## 11. 证据索引'
#: ⚠ **小节号**（⚠ `## 2.` – `#### 5.139`）
#: ⚠⚠⚥ **为什么不在号后面要求一个空白** —— ⚠ 有些标题是「`## 6.`」这种光杆
#:   ⇒ ⇒ ⚠ **要求空白 ⇒ ⇒ 那条标题的号就丢了** ⇒ ⇒ **指向它的引用会变成「落空」**
HEADING_NUM_RE = re.compile(r'^#{2,4}\s*(\d+(?:\.\d+)*)', re.M)
#: ⚠ **节号引用**（`§5.41` / `§ 4.1`）
SECTION_REF_RE = re.compile(r'§\s*(\d+(?:\.\d+)*)')
#: ⚠ **行号后缀**（⚠ `:12` · `:581-586` · `:22-26/79-114` · `:41,45-49,90`）
LINE_SUFFIX_RE = re.compile(r'[:：]\d[\d\-–]*(?:[/,]\d[\d\-–]*)*$')
#: ⚠ **文件后缀表**（⚠ 口径写死 —— ⚠ 这就是「什么算路径形状」的定义）
KNOWN_EXTS = ('.json', '.md', '.py', '.sh', '.yaml', '.yml', '.toml', '.plist',
              '.sql', '.db', '.log', '.txt', '.ts', '.js', '.jsonl', '.conf')
#: ⚠ **表格首格**（⚠ 表头那一行）
TABLE_HEADER_CELL = '结论'


import plan_coverage_probe as _pcp  # noqa: E402  —— 方案文档路径的唯一真源（引它，不复制）
import self_limit_audit as _sla  # noqa: E402  —— 仓内文件清单与读文本（引它，不复制）

# ────────────────────────────────────────────── 切与取（只读）

def slice_index_section(text):
    """⚠ **切出 §11 那一节** —— ⚠ 找不到 ⇒ ⇒ **不可判 ≠ 没有索引**。"""
    if not text:
        return ''
    i = text.find(INDEX_HEADING)
    if i < 0:
        return ''
    rest = text[i + len(INDEX_HEADING):]
    m = re.search(r'^##\s', rest, re.M)
    return rest[:m.start()] if m else rest


def parse_rows(section):
    """⚠ **取出 §11 的数据行**（⚠ 去掉表头与分隔行）。

    ⚠⚠⚥ **为什么按【表头那一格】去表头** —— ⚠ 不能无脑切掉第一行
    ⇒ ⇒ ⚠ **万一那张表没有表头，第一行就是真数据** ⇒ ⇒ **切掉就是丢一行**
    """
    rows = []
    for line in (section or '').split('\n'):
        t = line.strip()
        if not t.startswith('|'):
            continue
        if re.match(r'^\|[\s\-|:]+\|$', t):
            continue
        cells = [c.strip() for c in t.strip('|').split('|')]
        if len(cells) < 2:
            continue
        rows.append({'conclusion': cells[0], 'source': cells[1]})
    if rows and rows[0]['conclusion'] == TABLE_HEADER_CELL:
        rows = rows[1:]
    return rows


def clean_citation(token):
    """⚠ **把一个反引号里的 token 洗成【路径形状】** —— ⚠ 洗不出就老实说不是路径。

    ⚠⚠⚥ **四种形状**（⚠ 口径写死）：
      ① **machine** —— ⚠ `~/…` / `/…` ⇒ ⇒ **机器上的路径**
      ② **glob** —— ⚠ 含 `*` ⇒ ⇒ **模式，⚠ 没法查存在性**
      ③ **path** —— ⚠ 有 `/` 或已知后缀 ⇒ ⇒ **路径形状**
      ④ **not_path** —— ⚠ 其余（⚠ 字段名 · 命令 · 句子）

    ⚠⚠⚥⚠§ **⚠ 一个反引号里可能装的是【一条命令】** —— ⚠
      `scripts/agent_cell_probe.py --mode liveness` ⇒ ⇒ **它不是一个路径**
      ⇒ ⇒ ⚠ **照字面当路径 ⇒ ⇒ 首段在顶层、⚠ 而文件在 ⇒ ⇒ 会被误报成「落空」**
    ⇒ ⇒ ⇒ ✅ **修法**：⚠ **带空白的 token ⇒ ⇒ 按空白切开，⚠ 每个词各当一个候选**
      （⚠ `python3 scripts/x.py --mode offline` ⇒ ⇒ `scripts/x.py` 照样被认出来）
    """
    t = (token or '').strip()
    if not t:
        return None
    if ' ' in t or '\t' in t:
        # ⚠⚠⚥ **带空白 ⇒ ⇒ 那是命令 ⇒ ⇒ 逐词拆开当候选**
        out = []
        for word in t.split():
            piece = clean_citation(word)
            if piece and piece['kind'] != 'not_path':
                out.append(piece)
        if not out:
            return {'kind': 'not_path', 'path': t}
        return out
    t = (token or '').strip()
    if not t:
        return None
    if t.startswith(('~', '/')):
        return {'kind': 'machine', 'path': t}
    if '*' in t:
        return {'kind': 'glob', 'path': LINE_SUFFIX_RE.sub('', t)}
    c = LINE_SUFFIX_RE.sub('', t)
    if not c:
        return None
    # ⚠⚠⚥⚠§ **⚠ 本波自踩**：⚠ **形状判定必须落在【洗掉尾斜杠之前】** ——
    #   ⚠ `scripts/` 洗成 `scripts` ⇒ ⇒ **一个光杆目录名看着不像路径** ⇒ ⇒ **它被丢了**
    #   ⇒ ⇒ ⚠ **而一条引用指向一个目录，⚠ 是常态**
    if ('/' not in c) and not c.endswith(KNOWN_EXTS):
        return {'kind': 'not_path', 'path': c}
    return {'kind': 'path', 'path': c.rstrip('/')}


def repo_path_sets(repo_files):
    """⚠ **仓内可解析的路径集合**（⚠ 含目录 —— ⚠ 一条引用可能指向一个目录）。"""
    files = set((p or '').replace(os.sep, '/') for p in (repo_files or ()))
    files.discard('')
    dirs = set()
    for p in files:
        parts = p.split('/')
        for i in range(1, len(parts)):
            dirs.add('/'.join(parts[:i]))
    return files, dirs


def top_level_names(files):
    """⚠ **仓内顶层名字**（⚠ 目录名 ＋ 顶层文件名）。"""
    return {p.split('/')[0] for p in (files or ())}


# ────────────────────────────────────────────── 体检主体

def audit(text, repo_files=None):
    """⚠⚠⚥⚠§ **「证据索引」体检** —— ⚠ **只产读数、不判红**（⚠ 遵守「不再加门禁」）。

    ⚠⚠⚥ **hermetic** —— ⚠ `text` / `repo_files` **都可注入**
    ⇒ ⇒ ⚠ **夹具自带假索引表 ＋ 假仓内文件清单** ⇒ ⇒ **不读真仓**。
    ⚠⚠⚥ **读不到 ≠ 干净** —— ⚠ 方案文档或 §11 读不到 ⇒ ⇒ **不判红**。
    """
    out = {
        'readable': bool(text),
        'index': {'section_found': False, 'rows_total': 0},
        'scale': {},
        'tokens': {},
        'harm': {},
        'unjudgeable': {},
        'links': {},
        'verdict': 'UNREADABLE',
        'detail': '',
    }
    if not text:
        out['detail'] = '⚠ **方案文档读不到** ⇒ ⇒ **不可判 ≠ 没有索引**'
        return out
    section = slice_index_section(text)
    out['index'] = {'section_found': bool(section), 'rows_total': 0}
    if not section:
        out['detail'] = ('⚠ **§11「证据索引」读不到** ⇒ ⇒ '
                         '**不可判 ≠ 没有索引**')
        return out

    rows = parse_rows(section)
    out['index']['rows_total'] = len(rows)
    heads = set(HEADING_NUM_RE.findall(text))
    files, dirs = repo_path_sets(repo_files or ())
    top = top_level_names(files)

    token_kinds = {'reachable': 0, 'unreachable': 0, 'foreign': 0,
                   'machine': 0, 'glob': 0, 'not_path': 0}
    per_row = []
    for idx, row in enumerate(rows, 1):
        concl = row['conclusion']
        src = row['source']
        # ⚠⚠⚥ **两格分开找** —— ⚠ 不是为了防「拼出假号」（⚠ 拼的时候中间有空格 ⇒ ⇒ 拼不出假号）
        #   ⇒ ⇒ ⚠ **是为了让「结论里引的小节」与「出处里引的小节」各自成列** ⇒ ⇒ **报得出来源**
        refs = sorted({x for x in (SECTION_REF_RE.findall(concl)
                                   + SECTION_REF_RE.findall(src))
                       if x in heads})
        reachable, unreachable, foreign = [], [], []
        machine = glob = not_path = 0
        for m in re.finditer(r'`([^`\n]+)`', src):
            c = clean_citation(m.group(1))
            if not c:
                continue
            # ⚠⚠⚥ **一个 token 可能洗出【多个】候选**（⚠ 那是条命令）
            pieces = c if isinstance(c, list) else [c]
            for piece in pieces:
                kind = piece['kind']
                if kind == 'machine':
                    machine += 1
                    token_kinds['machine'] += 1
                    continue
                if kind == 'glob':
                    glob += 1
                    token_kinds['glob'] += 1
                    continue
                if kind == 'not_path':
                    not_path += 1
                    token_kinds['not_path'] += 1
                    continue
                p = piece['path']
                if p in files or p in dirs:
                    reachable.append(p)
                    token_kinds['reachable'] += 1
                elif p.split('/')[0] in top:
                    unreachable.append(p)
                    token_kinds['unreachable'] += 1
                else:
                    foreign.append(p)
                    token_kinds['foreign'] += 1
        if reachable:
            state = 'REACHABLE'
        elif unreachable:
            state = 'UNREACHABLE'
        elif foreign or machine or glob:
            state = 'OFF_REPO'
        else:
            state = 'NO_LOCATOR'
        per_row.append({
            'index': idx,
            'conclusion': concl,
            'state': state,
            'section_pointers': refs,
            'reachable': sorted(set(reachable)),
            'unreachable': sorted(set(unreachable)),
            'foreign': sorted(set(foreign)),
            'machine': machine,
            'glob': glob,
            'not_path': not_path,
        })

    def _has_path(r):
        return bool(r['reachable'] or r['unreachable'] or r['foreign']
                    or r['machine'] or r['glob'])

    # ⚠⚠⚥ **逐行也要报出来** —— ⚠ 「哪几行落空」必须能点开看
    out['rows'] = per_row

    with_sec = [r for r in per_row if r['section_pointers']]
    with_path = [r for r in per_row if _has_path(r)]
    both = [r for r in per_row if r['section_pointers'] and _has_path(r)]
    neither = [r for r in per_row if not r['section_pointers'] and not _has_path(r)]
    with_reach = [r for r in per_row if r['reachable']]
    harm = [r for r in per_row if r['unreachable']]
    partial = [r for r in harm if r['reachable']]
    off_repo = [r for r in per_row
                if not r['reachable'] and not r['unreachable']
                and (r['foreign'] or r['machine'])]
    no_locator = [r for r in per_row if not _has_path(r)]
    no_section = [r for r in per_row if not r['section_pointers']]

    out['tokens'] = dict(token_kinds)
    out['scale'] = {
        'rows_total': len(per_row),
        'rows_with_section_pointer': len(with_sec),
        'rows_with_path_pointer': len(with_path),
        'rows_with_reachable': len(with_reach),
        'rows_with_both': len(both),
        'rows_with_neither': len(neither),
        'note': '⚠ **规模面** ＝ 有多少行 · 两种指法各覆盖多少 · '
                '⚠ **本仓打得开的有几行**（⚠ 那才是【可复核的已验证】）；'
                '⚠ **与「危害面」不许折成一个数**',
    }
    out['harm'] = {
        'unreachable_rows': len(harm),
        'rows': [r['index'] for r in harm],
        'paths': sorted({p for r in harm for p in r['unreachable']}),
        'rows_partially_reachable': len(partial),
        'rows_partially_reachable_index': [r['index'] for r in partial],
        'note': '⚠⚠⚥ **「按字面在本仓打不开」** —— ⚠ 首段与本仓顶层同名'
                '（⚠ 看着像本仓的）· ⚠ 但本仓没有 ⇒ ⇒ **读者照着它去本仓找会扑空**；'
                '⚠ ⚠ **而本仓【判不出】成因**（⚠ 跨仓的裸路径 · ⚠ 对方仓的引文 · '
                '⚠ 还是本仓里已经没了）⇒ ⇒ **不可判 ≠ 坏了**；'
                '⚠ ⚠ **本判据只给【下界】** —— ⚠ 抓得住「按字面打不开」，'
                '⚠ **抓不住「跨仓路径已经失效」**',
    }
    out['unjudgeable'] = {
        'rows_off_repo': len(off_repo),
        'rows_off_repo_index': [r['index'] for r in off_repo],
        'rows_no_locator': len(no_locator),
        'rows_no_locator_index': [r['index'] for r in no_locator],
        'note': '⚠ **机器指不到它的出处** —— ⚠ 「不可判 ≠ 零」；'
                '⚠ **「定位得到」≠「复核得了」**'
                '（⚠ 出处在别的仓 / 在机器上 · ⚠ 人照样找得到）',
    }
    out['links'] = {
        'rows_without_section_pointer': len(no_section),
        'rows': [r['index'] for r in no_section],
        'note': '⚠ **按号找节落空的行** —— ⚠ 索引的「指路」功能对它们不成立；'
                '⚠ ⚠ **本判据【判不出】那些结论在方案里有没有对应的小节**'
                '⇒ ⇒ **不可判**',
    }
    if harm:
        out['verdict'] = 'UNREACHABLE_FOUND'
    elif no_section:
        out['verdict'] = 'PARTLY_TRACEABLE'
    else:
        out['verdict'] = 'FULLY_TRACEABLE'
    out['detail'] = (
        '⚠ **§11 证据索引 %d 行**：⚠ **有节号指路 %d 行 · 有路径指路 %d 行**'
        '（⚠ 两样都有 **%d** 行 · ⚠ 两样都没有 **%d** 行）\n'
        '⚠ **可达面**：⚠ **%d 行**的出处在本仓打得开（⚠ 那才是【可复核的已验证】）\n'
        '⚠ **危害面**：⚠ **%d 行**的出处【按字面在本仓打不开】'
        '（⚠ 首段与本仓顶层同名）\n'
        '⚠ **不可判面**：⚠ **%d 行**的出处只在仓外 / 机器上（⚠ 本仓复核不了）· '
        '⚠ **%d 行**的出处一个路径形状都没有（⚠ 机器指不到）'
        % (len(per_row), len(with_sec), len(with_path), len(both), len(neither),
           len(with_reach), len(harm), len(off_repo), len(no_locator)))
    return out


# ────────────────────────────────────────────── 人读的一份

def render(out):
    """⚠ **人读的一份** —— ⚠ **三个面分开**（⚠ 不许折成一个数）。"""
    lines = []
    lines.append('⚠ **「证据索引」体检**（§5.140 · 只读 · 不判红）')
    if not out.get('readable') or not out.get('index', {}).get('section_found'):
        lines.append('  ⚠ %s' % out.get('detail', '方案文档读不到'))
        return '\n'.join(lines)
    scale = out['scale']
    harm = out['harm']
    unj = out['unjudgeable']
    links = out['links']
    lines.append('  · §11 证据索引：**%d 行**（⚠ 有节号指路 **%d** · ⚠ 有路径指路 **%d**'
                 ' ⇒ ⇒ **两样都有 %d** · ⚠ **两样都没有 %d**）'
                 % (scale['rows_total'], scale['rows_with_section_pointer'],
                    scale['rows_with_path_pointer'], scale['rows_with_both'],
                    scale['rows_with_neither']))
    lines.append('  · **可达面**：**%d 行**的出处在本仓打得开（⚠ 那才是【可复核的已验证】）'
                 % scale['rows_with_reachable'])
    lines.append('  · **危害面**：**%d 行**的出处按字面在本仓打不开（⚠ 行 %s）'
                 % (harm['unreachable_rows'],
                    ', '.join(str(r) for r in harm['rows']) or '—'))
    lines.append('  · **不可判面**：**%d 行**的出处只在仓外 / 机器上'
                 '（⚠ 本仓复核不了）· **%d 行**的出处一个路径形状都没有'
                 % (unj['rows_off_repo'], unj['rows_no_locator']))
    lines.append('  · **连线面**：**%d 行**没有节号指路（⚠ 按号找节落空）'
                 % links['rows_without_section_pointer'])
    lines.append('')
    lines.append('落空的出处（⚠ 首段与本仓顶层同名 ⇒ ⇒ 看着像本仓的 ⇒ ⇒ 本仓没有）：')
    for p in harm['paths']:
        lines.append('  ✗ %s' % p)
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description='「证据索引」体检（只读 · 不判红 · 不加门禁面）')
    ap.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    ap.add_argument('--plan', default=None, help='方案文档路径（默认取仓内那一份）')
    ap.add_argument('--now', default=None, help='测量时刻（ISO 8601 · 可注入）')
    ap.add_argument('--json', action='store_true', help='出 JSON')
    args = ap.parse_args(argv)

    root = Path(args.root)
    plan = Path(args.plan) if args.plan else root / _pcp.PLAN_DOC
    text = _sla.read_text(str(plan))
    out = audit(text, repo_files=_sla.list_repo_files(root))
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
