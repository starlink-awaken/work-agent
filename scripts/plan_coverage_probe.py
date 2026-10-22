#!/usr/bin/env python3
"""方案自审探针：给**方案文档自己**做「声明 vs 执行」对账。

这一轮反复出现的病是「**声明与执行之间的缝隙从未被当作验收对象**」。
到目前为止，这个规律都用在**别的系统**上：卡片、kems、策展、agent cell、
记忆层。本探针把它用在**方案自身** —— 因为方案里写满了会腐的数字：

  * 「合同测试 36 → **84 项**」—— 数字会变，写进文档就开始腐
  * 「退出码 4 / 5 / 6」—— 探针源码改了，文档还写着旧码
  * 「`scripts/xxx.py`」—— 引用的文件可能根本不存在
  * §4 的九个角度 —— **正文里一个探针都没引用**，读数全在后面的订正小节里

本探针做五件事：

  ① **引用存在性** —— `AGENTS.md`（本仓运行契约登记表）里提到的每个本仓
     `scripts/*.py` / `tests/*.py`，实际存在吗？
  ② **登记完整性** —— 本仓每个 `scripts/*_probe.py`，在 `AGENTS.md` 里
     **有没有登记**？没登记 = 存在但没人知道怎么用的**幽灵能力**。
  ③ **数字对账** —— 方案声明的「N 项合同测试」与测试文件里的实际项数一致吗？
     特别盯**说多了**的（`overstated`）：那说明有人删了测试或探针退化了。
  ④ **退出码对账** —— 声明的「退出码 N」在探针源码里真的存在吗？
  ⑤ **角度覆盖度** —— §4 的九个角度，各自有没有配只读探针？
     **没有的列出来** —— 那是「只有文字声明、没有机器可判读数」的缺口。

**归属规则**：声明散落在散文里，靠行内提及不可靠。本探针用
**「同小节内最近一次提到的探针」**来归属（行内有提及就用行内的），
并给每条声明标注**置信度**，方便人复核。

**只读**：只读文档与源码文本，**不执行任何被检查的脚本、不跑测试、不写任何文件**。
测试项数用**静态计数**（数 `def test_`）—— 继承来的 test 方法数不出来，
所以报的是**静态下界**，如实标注。

用法：
    python3 scripts/plan_coverage_probe.py
    python3 scripts/plan_coverage_probe.py --json
    python3 scripts/plan_coverage_probe.py --fail-on-plan-drift   # CI 用

退出码：0 = 正常；1 = 用法或输入错误；
2 = `--fail-on-plan-drift` 且方案/契约与实物有漂移。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys

DEFAULT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAN_DOC = 'docs/2026-10-22-GLOBAL-ITERATION-PLAN.md'
AGENTS_DOC = 'AGENTS.md'

# ── 文档里各种「声明」的抽取 ──────────────────────────────────
# 本仓平铺路径（**不含子目录**）—— 跨仓引用（如 omostation 的
# `projects/runtime/scripts/...`）不能机器判定，故不纳入核对范围
SCRIPT_REF_RE = re.compile(r'(?<![\w/])scripts/[A-Za-z0-9_.-]+\.py')
TEST_REF_RE = re.compile(r'(?<![\w/])tests/[A-Za-z0-9_.-]+\.py')
PROBE_NAME_RE = re.compile(r'(?<![\w])(?!test_)([a-z][a-z0-9_]*_probe)\b')
HEADING_RE = re.compile(r'^(#{2,4})\s+(.+?)\s*$', re.M)
TOP_BULLET_RE = re.compile(r'^-\s')
ANGLE_HEADING_RE = re.compile(r'^###\s+(4\.\d+)\s+(.+?)\s*$', re.M)
# 「N 项合同测试」类声明 —— 只认明确挂在「测试」上的数字；
# 「全量 456 项全绿」这种**总体计数**不算某个探针的声明
CLAIM_PATTERNS = (
    re.compile(r'(\d+)\s*项合同测试'),
    re.compile(r'合同测试\s*(\d+)\s*→\s*\**(\d+)\s*项'),
    re.compile(r'(\d+)\s*→\s*\**(\d+)\s*项'),
    re.compile(r'合同测试\s*\**\s*(\d+)\s*\**\s*项'),
    re.compile(r'测试\s*(\d+)\s*→\s*\**(\d+)\s*项'),
)
EXIT_CODE_RE = re.compile(r'退出码\s*\**\s*(\d+(?:\s*/\s*\d+)*)')
EVIDENCE_TAGS = ('[已验证]', '[设计]', '[待核]', '[用户陈述]')


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _read(path):
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            return fh.read()
    except OSError:
        return None


def parse_bullet_blocks(text):
    """顶层 bullet → 块。块 = 一条顶层 `- ` ＋ 它的缩进子行。

    这是**唯一可靠的归属单位**：AGENTS.md 里每个探针一个条目，
    声明（项数 / 退出码）都在自己那条目里。
    """
    blocks = []
    cur = None
    for line in text.splitlines():
        if TOP_BULLET_RE.match(line):
            if cur:
                blocks.append(cur)
            cur = {'title': line[2:].strip(), 'lines': [line]}
        elif cur is not None:
            if line.startswith('  ') or not line.strip():
                cur['lines'].append(line)
            else:
                blocks.append(cur)
                cur = None
    if cur:
        blocks.append(cur)
    for b in blocks:
        b['text'] = '\n'.join(b['lines'])
    return blocks


def block_probe(block):
    """块归属的探针 = **块内第一个** `scripts/X_probe.py`。

    为什么取「第一个」而不是「全部」：策展探针的条目里**复用了**
    `scripts/memory_layer_probe.py`（域与 data_class 判定复用它）——
    若按「块内出现的所有探针」归属，策展的退出码会记到记忆层头上。
    """
    m = re.search(r'scripts/([a-z][a-z0-9_]*_probe)\.py', block['text'])
    return m.group(1) if m else None


def extract_claims(text):
    """抽 (声明值, 行号)。"""
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for pat in CLAIM_PATTERNS:
            m = pat.search(line)
            if not m:
                continue
            groups = [g for g in m.groups() if g is not None]
            try:
                value = int(groups[-1])
            except (TypeError, ValueError):
                continue
            out.append({'value': value, 'line': lineno})
            break
    return out


def extract_exit_codes(text):
    """抽 (退出码, 行号) —— 「退出码 2 / 3 / 5」这种**列表**要全抽出。"""
    out = []
    for lineno, line in enumerate(text.splitlines(), 1):
        for m in EXIT_CODE_RE.finditer(line):
            for code_str in re.findall(r'\d+', m.group(1)):
                try:
                    code = int(code_str)
                except ValueError:
                    continue
                out.append({'code': code, 'line': lineno})
    return out


def block_line_numbers(text):
    """每个顶层 bullet 块 → 它占据的行号集合。"""
    out = []
    start = None
    for lineno, line in enumerate(text.splitlines(), 1):
        if TOP_BULLET_RE.match(line):
            if start is not None:
                out.append((start, lineno - 1))
            start = lineno
        elif start is not None and not (line.startswith('  ') or not line.strip()):
            out.append((start, lineno - 1))
            start = None
    if start is not None:
        out.append((start, len(text.splitlines())))
    return out


def count_tests(test_path):
    """静态计数 `def test_` —— **静态下界**（继承来的方法数不出来）。"""
    text = _read(test_path)
    if text is None:
        return None
    return len(re.findall(r'^\s*def test_', text, re.M))


def source_has_exit_code(script_path, code):
    text = _read(script_path)
    if text is None:
        return None
    return re.search(r'return\s+%d\b' % code, text) is not None


def collect_angles(text):
    """§4 的九个角度 → 每节提到的探针 + 证据标注计数。

    ⚠ 小节边界必须取**下一个任意标题**（不限 `4.x`）——
    否则最后一个角度（§4.9）会把 §5 之后的全部内容都算进来。
    """
    all_heads = list(HEADING_RE.finditer(text))
    out = []
    for i, m in enumerate(ANGLE_HEADING_RE.finditer(text)):
        number, name = m.group(1), m.group(2)
        start = m.end()
        end = len(text)
        for h in all_heads:
            if h.start() > m.start():
                end = h.start()
                break
        body = text[start:end]
        probes = sorted(set(PROBE_NAME_RE.findall(body)))
        out.append({
            'angle': number,
            'name': name,
            'probes': probes,
            'has_probe': bool(probes),
            'evidence_tags': {t: body.count(t) for t in EVIDENCE_TAGS},
        })
    return out


def audit(root, plan_doc=PLAN_DOC, agents_doc=AGENTS_DOC):
    out = {
        'generated_at': _now().isoformat(timespec='seconds'),
        'root': root,
        'documents': [],
        'references': [],
        'missing_references': [],
        'unregistered_probes': [],
        'test_count_claims': [],
        'exit_code_claims': [],
        'angles': [],
        'probe_inventory': [],
        'summary': {},
    }

    # ── 本仓探针清单（权威来自实物，不是文档） ──
    scripts_dir = os.path.join(root, 'scripts')
    probes = []
    if os.path.isdir(scripts_dir):
        for fn in sorted(os.listdir(scripts_dir)):
            if fn.endswith('_probe.py'):
                probes.append(fn[:-3])
    out['probe_inventory'] = [{
        'probe': p,
        'script_exists': os.path.exists(os.path.join(scripts_dir, p + '.py')),
        'test_exists': os.path.exists(
            os.path.join(root, 'tests', 'test_%s.py' % p)),
    } for p in probes]

    # ── ① 引用存在性（只查 AGENTS.md：本仓运行契约登记表） ──
    agents_text = _read(os.path.join(root, agents_doc))
    plan_text = _read(os.path.join(root, plan_doc))
    out['documents'] = [
        {'path': plan_doc, 'exists': plan_text is not None},
        {'path': agents_doc, 'exists': agents_text is not None},
    ]
    if agents_text is not None:
        refs = set(SCRIPT_REF_RE.findall(agents_text)) | \
            set(TEST_REF_RE.findall(agents_text))
        for ref in sorted(refs):
            exists = os.path.exists(os.path.join(root, ref))
            out['references'].append(
                {'doc': agents_doc, 'path': ref, 'exists': exists})
            if not exists:
                out['missing_references'].append(
                    {'doc': agents_doc, 'path': ref})

        # ── ② 登记完整性：每个探针在 AGENTS.md 里有没有被登记 ──
        blocks = parse_bullet_blocks(agents_text)
        ranges = block_line_numbers(agents_text)
        registered = {}
        for blk, (lo, hi) in zip(blocks, ranges):
            probe = block_probe(blk)
            if not probe:
                continue
            registered.setdefault(probe, []).append((blk, lo, hi))
        out['probe_inventory'] = [{
            'probe': p,
            'script_exists': os.path.exists(
                os.path.join(scripts_dir, p + '.py')),
            'test_exists': os.path.exists(
                os.path.join(root, 'tests', 'test_%s.py' % p)),
            'registered': p in registered,
            'declared_tests': None,
            'actual_tests': None,
        } for p in probes]
        for p in probes:
            out['unregistered_probes'].append(
                {'probe': p, 'registered': p in registered})
        out['unregistered_probes'] = [
            u for u in out['unregistered_probes'] if not u['registered']]

        # ── ③ 数字对账（AGENTS.md 的登记条目内 —— 归属可靠） ──
        for probe, entries in sorted(registered.items()):
            actual = count_tests(
                os.path.join(root, 'tests', 'test_%s.py' % probe))
            if actual is None:
                continue
            for blk, lo, hi in entries:
                for claim in extract_claims(blk['text']):
                    out['test_count_claims'].append({
                        'doc': agents_doc, 'probe': probe,
                        'claimed': claim['value'], 'actual': actual,
                        'line': lo + claim['line'] - 1,
                        'matches': claim['value'] == actual,
                        'overstated': claim['value'] > actual,
                    })
            for item in out['probe_inventory']:
                if item['probe'] == probe:
                    item['actual_tests'] = actual
                    item['declared_tests'] = max(
                        [c['claimed'] for c in out['test_count_claims']
                         if c['probe'] == probe] or [None])

        # ── ④ 退出码对账（AGENTS.md 的登记条目内） ──
        for probe, entries in sorted(registered.items()):
            for blk, lo, hi in entries:
                for ec in extract_exit_codes(blk['text']):
                    present = source_has_exit_code(
                        os.path.join(root, 'scripts', '%s.py' % probe),
                        ec['code'])
                    if present is None:
                        continue
                    out['exit_code_claims'].append({
                        'doc': agents_doc, 'probe': probe, 'code': ec['code'],
                        'line': lo + ec['line'] - 1, 'in_source': present,
                    })

    # ── ⑤ 角度覆盖度 + 方案里的探针是否都已登记 ──
    if plan_text is not None:
        out['angles'] = collect_angles(plan_text)
        plan_probes = sorted(set(PROBE_NAME_RE.findall(plan_text)))
        registered_names = {u['probe'] for u in out['unregistered_probes']}
        out['plan_probes_not_registered'] = [
            p for p in plan_probes if p in registered_names]

    # ── 汇总 ──
    # 「当前口径」= 该探针在登记处声明的**最大**项数
    # （历史小节可能声明过更小的值 —— 那是过程记录，不是当前基线）
    current = {}
    for c in out['test_count_claims']:
        key = (c['doc'], c['probe'])
        prev = current.get(key)
        if prev is None or c['claimed'] > prev['claimed']:
            current[key] = c
    out['current_claims'] = [
        {'doc': k[0], 'probe': k[1], 'claimed': v['claimed'],
         'actual': v['actual'], 'matches': v['matches']}
        for k, v in sorted(current.items())]
    # ⚠ 漂移判定**必须**由 `matches` 驱动 —— 让它成为唯一真值来源，
    # 否则「对不对得上」这个字段就只是个摆设。
    out['current_claim_mismatches'] = [
        c for c in out['current_claims'] if not c['matches']]
    overstated = [c for c in out['test_count_claims'] if c['overstated']]
    exit_mismatch = [c for c in out['exit_code_claims'] if not c['in_source']]
    angles_without = [a['angle'] for a in out['angles'] if not a['has_probe']]
    # 每个探针都必须自带合同测试 —— 少了测试的探针是**静默的洞**：
    # 它照样能跑、照样能出读数，但**没人守着它的行为**
    probes_without_test = [p['probe'] for p in out['probe_inventory']
                           if not p.get('test_exists')]
    out['probes_without_test'] = probes_without_test
    out['summary'] = {
        'probes_in_repo': len(out['probe_inventory']),
        'references_checked': len(out['references']),
        'missing_references': len(out['missing_references']),
        'unregistered_probes': len(out['unregistered_probes']),
        'probes_without_test': len(probes_without_test),
        'count_claims_checked': len(out['test_count_claims']),
        'count_claims_overstated': len(overstated),
        'current_claims_mismatched': len(out['current_claim_mismatches']),
        'exit_code_claims_checked': len(out['exit_code_claims']),
        'exit_code_claims_mismatched': len(exit_mismatch),
        'angles_total': len(out['angles']),
        'angles_without_probe': angles_without,
        'drifted': bool(out['missing_references'] or out['unregistered_probes']
                        or overstated or exit_mismatch
                        or out['current_claim_mismatches']
                        or probes_without_test),
    }
    return out


def render(data):
    s = data['summary']
    lines = []
    lines.append('方案自审（只读 · 实测）—— 方案文档自己有没有说谎')
    lines.append(f"  文档: {', '.join(d['path'] for d in data['documents'])}")
    lines.append(f"  本仓探针: {s['probes_in_repo']} 个")
    lines.append(f"  引用核对（AGENTS.md）: {s['references_checked']} 处 → "
                 f"**{s['missing_references']} 处指向不存在的文件**")
    for m in data['missing_references']:
        lines.append(f"    ✗ `{m['path']}`")
    lines.append(f"  登记完整性: **{s['unregistered_probes']} 个探针没在 AGENTS.md 登记**"
                 f"（存在但没人知道怎么用 = 幽灵能力）")
    for u in data['unregistered_probes']:
        lines.append(f"    ✗ scripts/{u['probe']}.py")
    lines.append(f"  探针自带合同测试: **{s['probes_without_test']} 个探针没有测试**"
                 f"（没有测试的探针是**静默的洞**）")
    for u in data.get('probes_without_test') or []:
        lines.append(f"    ✗ tests/test_{u}.py 不存在")
    lines.append(f"  测试项数声明: {s['count_claims_checked']} 条 → "
                 f"当前口径对不上 {s['current_claims_mismatched']} 条"
                 f"（其中**说多了** {s['count_claims_overstated']} 条）")
    for c in data.get('current_claim_mismatches') or []:
        lines.append(f"    ✗ {c['probe']}: 声明 {c['claimed']} 项 / "
                     f"实际 {c['actual']} 项")
    lines.append(f"  退出码声明: {s['exit_code_claims_checked']} 条 → "
                 f"**{s['exit_code_claims_mismatched']} 条在源码里找不到**")
    for c in data['exit_code_claims']:
        if not c['in_source']:
            lines.append(f"    ✗ {c['probe']}: 退出码 {c['code']}"
                         f"（源码里没有 `return {c['code']}`）")
    lines.append(f"  §4 角度覆盖: {s['angles_total']} 个角度 → "
                 f"**{len(s['angles_without_probe'])} 个角度本节没有引用任何探针**")
    for a in data['angles']:
        flag = '✓' if a['has_probe'] else '✗'
        tags = '  '.join(f'{k}×{v}' for k, v in a['evidence_tags'].items() if v)
        lines.append(f"    {flag} §{a['angle']} {a['name'][:24]}"
                     f"  探针={a['probes'] or '（无）'}  {tags}")
    lines.append(f"  判定: {'**有漂移**' if s['drifted'] else '✓ 无漂移'}")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description='方案自审只读探针')
    ap.add_argument('--root', default=DEFAULT_ROOT, help='仓库根目录')
    ap.add_argument('--plan', default=PLAN_DOC)
    ap.add_argument('--agents', default=AGENTS_DOC)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--fail-on-plan-drift', action='store_true',
                    help='方案/契约与实物有漂移时退出码 2')
    args = ap.parse_args(argv)
    data = audit(args.root, args.plan, args.agents)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    if args.fail_on_plan_drift and data['summary']['drifted']:
        s = data['summary']
        print(f"方案漂移: 缺引用 {s['missing_references']} 处 / "
              f"未登记探针 {s['unregistered_probes']} 个 / "
              f"探针无合同测试 {s['probes_without_test']} 个 / "
              f"当前口径对不上 {s['current_claims_mismatched']} 条 / "
              f"退出码对不上 {s['exit_code_claims_mismatched']} 条 / "
              f"说多了 {s['count_claims_overstated']} 条 —— "
              f"文档与实物已经对不上了", file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
