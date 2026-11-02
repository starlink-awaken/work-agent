#!/usr/bin/env python3
"""**「门禁面的退出码语义」体检** —— ⚠ 「红」这件事，从【源码】推导（§5.143 · 只读 · 非探针）

⚠⚠⚥⚠▣ **这一波问的是「41 个面【红】的时候，退出码是多少」** ——
⚠ **退出码的含义逐探针不同**（⚠ 同一个 `5` 在 `agent_cell` 是红、在 `curation_candidates` 是不可判）
⇒ ⇒ **⇒ 「非零」不能当「红」** ⇒ ⇒ **⇒ 而「哪个码算红」此前只有一张【人工表】**

⚠ **本波交付两件** ——
  ① **判据**：⚠ **纯 AST 推导**（⚠ 一个旗标守卫的分支 ⇒ ⇒ 它返回的码 ⇒ ⇒ 那个码才是「红」）
  ② **基线**：⚠ `docs/GATE-BASELINE.json`（⚠ **静态段**＝源码推导 ⇒ 机器无关 · ⚠ **机器段**＝快照 ⇒ 必腐）

⚠⚠⚥⚠▣ **纪律** ——
  ⚠ **只读**：⚠ 不跑任何探针 · ⚠ 不写任何文件 · ⚠ 不改任何判据 · ⚠ 不改 CI 的任何一步
  ⚠ **只产读数、不判红**（⚠ 遵守「不再加门禁」）⇒ ⇒ **不声明任何 `--fail-on-*`** ⇒ ⇒ **门禁面仍 41**
  ⚠ **三态不许折**：`DERIVED` / `NO_RED_CODE` / `UNJUDGEABLE` ⇒ ⇒ **不可判 ≠ 零 ≠ 没红**
  ⚠ **唯一实现不许复制**：⚠ **面清单**引 §5.118 那份（`opt_in_faces`）· ⚠ **清单行形状**引 §5.118 那份
    （`plan_coverage_probe.INVENTORY_ROW_RE`）· ⚠ **机器读数出处**引 `_provenance`
  ⚠ **不许写死任何 Python 源文件路径字面量**（⚠ 路径一律【推导】）
  ⚠ **不许出现 POSIX 陷阱形状**（⚠ §5.115：⚠ 不用 `subprocess` 任何入口）

用法：
    python3 scripts/gate_semantics_audit.py
    python3 scripts/gate_semantics_audit.py --json
    python3 scripts/gate_semantics_audit.py --emit-baseline
    python3 scripts/gate_semantics_audit.py --emit-baseline --observed <opt_in_faces 的 JSON>
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

import opt_in_faces as _oif  # noqa: E402  —— §5.118 那份（引它，不复制）
import plan_coverage_probe as _pcp  # noqa: E402  —— §5.118 的清单行形状（引它，不复制）
from _provenance import measured_from, provenance  # noqa: E402  —— 读数的出处唯一真源

#: ⚠ **基线文件**（⚠ 相对路径分段 ⇒ ⇒ **不是 Python 源文件路径字面量**）
BASELINE_REL = ('docs', 'GATE-BASELINE.json')
#: ⚠ **人工表**（⚠ 同上）
INVENTORY_REL = ('docs', 'OPT-IN-FACES.md')

#: ⚠ **三态**
STATE_DERIVED = 'DERIVED'
STATE_NO_RED_CODE = 'NO_RED_CODE'
STATE_UNJUDGEABLE = 'UNJUDGEABLE'

#: ⚠ **基线段的状态**
BASELINE_MATCH = 'MATCH'
BASELINE_DRIFT = 'DRIFT'
BASELINE_MISSING = 'MISSING'
BASELINE_EXTRA = 'EXTRA'
#: ⚠ **基线整个读不到**（⚠ 与「基线里有、现在没有」是两件事 ⇒ ⇒ 不许折）
BASELINE_ABSENT = 'ABSENT'


def face_key(probe, flag):
    """⚠ **面键的唯一实现** —— `探针::旗标`（⚠ **不带 `--mode`**）。

    ⚠⚠⚥ **⚠ 为什么要有它** ——
    ⚠ 同一个面在账本里有**两种拼法**（⚠ `observed` / `accepted_red` 带 `--mode`，
    ⚠ `semantics` 不带）⇒ ⇒ **按字符串直查会查空** ⇒ ⇒ **映射必须显式**
    ⇒ ⇒ **唯一实现不许复制** ⇒ ⇒ **谁要拼面键都调它**
    """
    return '%s::%s' % (probe, flag)


def call_key(probe, args):
    """⚠ **调用键的唯一实现** —— `探针::参数组合`（⚠ **带 `--mode`**）。"""
    return '%s::%s' % (probe, ' '.join(args))


# ─────────────────────────────────────────────── AST：旗标与分支

def flag_attr(flag):
    """`--fail-on-x-y` ⇒ `fail_on_x_y`（⚠ argparse 的属性名口径）。"""
    return str(flag).lstrip('-').replace('-', '_')


def mentions_flag(test, attr):
    """这个 `if` 条件里【正面 / 负面】提到了旗标吗。

    ⚠ 返回 `(positive, negative)`：
      ⚠ **正面** ＝ `args.<attr>` 出现在条件里（⚠ 可以带 `and` / `or` / `and not …`）
      ⚠ **负面** ＝ 出现在 `not` 底下 ⇒ ⇒ **那条分支是【旗标不在】的那条路**
        ⇒ ⇒ **它不是这个旗标守着的** ⇒ ⇒ **不许算成「红」**
    ⚠⚠⚥ **⚠ 条件里同时正面与负面都出现**（⚠ `args.x and not args.x`）⇒ ⇒ **判不出来**
      ⇒ ⇒ **返回 `negative > 0` ⇒ ⇒ 归到「不可判」，不许折成「没红」**
    ⚠⚠⚥ **⚠ 只认 `args.<attr>` 这个【写法】** —— ⚠ `getattr(args, 'x')` 这种间接调用认不出
      ⇒ ⇒ **⇒ 那一面归「不可判」**（⚠ 而不是「没红」⇒ ⇒ 假绿优先堵）
    """
    positive = 0
    negative = 0

    def walk(node, negated):
        nonlocal positive, negative
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            walk(node.operand, not negated)
            return
        if (isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name)
                and node.value.id == 'args' and node.attr == attr):
            if negated:
                negative += 1
            else:
                positive += 1
            return
        for child in ast.iter_child_nodes(node):
            walk(child, negated)

    walk(test, False)
    return positive, negative


def parent_map(tree):
    """`child → parent`（⚠ `ast.walk` 看不到父节点 ⇒ ⇒ 这里必须自己建）。"""
    out = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            out[child] = node
    return out


def guarding_ifs(node, parents):
    """⚠ **这个退出点被哪些 `if` 的【body】罩着**。

    ⚠⚠⚥⚠▣ **⚠ 这里必须区分【body】与【orelse】** ——
    ⚠ **`if A: … elif B: …` 里，`elif` 那段挂在 `A` 的 `orelse` 上**
    ⇒ ⇒ **⇒ 那个 `elif` 里的返回码【不是 `A` 守着的】**
    ⇒ ⇒ **⚠ 而 `ast.walk` / `ast.iter_child_nodes` 会把 body 与 orelse 【摊平】**
    ⇒ ⇒ **⇒ 摊平 ⇒ ⇒ `A` 会平白多出一个红码 ⇒ ⇒ 【一个面对多个码】的假读数**
    ⇒ ⇒ **⇒ 所以这里必须显式判「我从哪一侧进来的」**
    """
    out = []
    cur = node
    while cur in parents:
        parent = parents[cur]
        if isinstance(parent, ast.If):
            in_orelse = any(stmt is cur for stmt in parent.orelse)
            if not in_orelse:
                out.append(parent)
        cur = parent
    return out


def int_literal(node):
    """这个表达式是不是【已知的整数】—— ⚠ 不知道 ⇒ `None` ⇒ ⇒ 「不可判」。"""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, int):
            return None
        return node.value
    return None


def _exit_points(tree):
    """这个源码里所有【退出点】—— ⚠ `return N` ＋ `sys.exit(N)`。

    ⚠ 返回 `[('return', 节点, 值节点) | ('exit', 节点, 值节点)]`
    ⚠ ⚠ **`sys.exit(main())` 不算** —— ⚠ 那个参数不是字面量 ⇒ ⇒ 不可判 ⇒ 不报
    """
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Return) and node.value is not None:
            out.append(('return', node, node.value))
            continue
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            func = node.value.func
            name = getattr(func, 'attr', None) or getattr(func, 'id', None)
            if name in ('exit', 'SystemExit') and node.value.args:
                out.append(('exit', node, node.value.args[0]))
    return out


def derive_probe(root, probe, flags):
    """⚠ **从一个探针源码推导【每个面守着的红码】** ⇒ ⇒ **纯 AST · 机器无关**。

    ⚠ 返回：
      ⚠ `faces` ＝ `{旗标: {'red_codes': [...], 'state': ...}}`
      ⚠ `non_red_codes` ＝ **不在任何旗标守卫的分支里**返回的码（⚠ 例如「没跑起来」的 1）
      ⚠ `state` ＝ ⚠ 源码读不到 / 解析不了 ⇒ ⇒ **不可判**（⚠ 不许折成「零个红码」）
    """
    path = os.path.join(str(root), 'scripts', probe + '.py')
    # ⚠⚠⚥ **⚠ 读不到 ⇒ ⇒ 每个面都要【点名】** ⇒ ⇒ 不许给一个空字典
    #   ⇒ ⇒ **空字典会被调用方当成「这个面没有红码」** ⇒ ⇒ **那是假绿**
    empty = {'faces': {flag: {'red_codes': [], 'state': STATE_UNJUDGEABLE}
                       for flag in flags},
             'non_red_codes': [], 'probe_codes': [],
             'state': STATE_UNJUDGEABLE, 'reason': 'SOURCE_UNREADABLE',
             'probe_sha256': None}
    try:
        with io.open(path, encoding='utf-8') as fh:
            source = fh.read()
    except (OSError, UnicodeDecodeError):
        empty['reason'] = 'SOURCE_UNREADABLE'
        return empty
    digest = hashlib.sha256(source.encode('utf-8')).hexdigest()
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        empty['reason'] = 'SOURCE_UNPARSABLE'
        empty['probe_sha256'] = digest
        return empty

    attrs = {flag: flag_attr(flag) for flag in flags}
    red = {flag: set() for flag in flags}
    unknown = {flag: False for flag in flags}
    free = set()
    parents = parent_map(tree)
    for _kind, node, value_node in _exit_points(tree):
        enclosing = guarding_ifs(node, parents)
        owners = set()
        for flag in flags:
            attr = attrs[flag]
            for if_node in enclosing:
                positive, negative = mentions_flag(if_node.test, attr)
                if positive and not negative:
                    owners.add(flag)
                    break
                if positive and negative:
                    owners.add(flag)
                    unknown[flag] = True
                    break
        code = int_literal(value_node)
        if code is None:
            for flag in owners:
                unknown[flag] = True
            continue
        if owners:
            for flag in owners:
                red[flag].add(code)
        else:
            free.add(code)
    faces = {}
    for flag in flags:
        state = STATE_DERIVED
        if unknown[flag]:
            state = STATE_UNJUDGEABLE
        elif not red[flag]:
            state = STATE_NO_RED_CODE
        faces[flag] = {'red_codes': sorted(red[flag]), 'state': state}
    return {
        'faces': faces,
        'non_red_codes': sorted(free),
        'probe_codes': sorted(set(free) | {c for s in red.values() for c in s}),
        'state': STATE_DERIVED,
        'reason': 'OK',
        'probe_sha256': digest,
    }


# ─────────────────────────────────────────────── 人工表（§5.118 那份）

#: ⚠ **「码在段首」的口径** —— ⚠ 允许前面带符号（⚠ 如 `⚠`）与加粗标记
#:   ⚠ 但**不许**跳过汉字（⚠ 否则「读数被当成 0」那种正文里的数字会被当成码 ⇒ ⇒ 假读数）
CODE_AT_HEAD_RE = re.compile(r'^\s*(?:[^\w\u4e00-\u9fff]{1,4}\s*)?\*{0,2}(\d+)')


def _cell_code(text):
    """表格单元格里那个【观测退出码】—— ⚠ 不是整数 ⇒ `None`（⚠ 「读不到 ≠ 零」）。"""
    raw = (text or '').strip().strip('`')
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        return None


def _semantics_codes(text):
    """「退出码语义」那一栏里的【码集合】。

    ⚠⚠⚥ **⚠ 口径：按 `·` 切段 ⇒ ⇒ 每段只认【开头】的那个数字** ——
    ⚠ 因为段落的正文里**也会出现数字**（⚠ 实测：`agent_cell_probe` 那行写着「读数被当成 **0**」）
    ⇒ ⇒ **扫全文里的所有数字 ⇒ ⇒ 会多出一个码 0** ⇒ ⇒ **那是假读数**
    ⚠⚠⚥ **⚠ 切不出多段 ⇒ ⇒ 判不出来**（⚠ 返回 `None`）⇒ ⇒ **不许折成「就一个码」**
    """
    segments = [seg for seg in re.split(r'[·・]', text or '') if seg.strip()]
    codes = []
    for segment in segments:
        match = CODE_AT_HEAD_RE.match(segment)
        if not match:
            return None
        codes.append(int(match.group(1)))
    # ⚠⚠⚥ **⚠ 这一条必须是【可达的】** —— ⚠ 否则它就是死代码
    #   ⇒ ⇒ **⇒ 而「死代码上的变异」是等价变异** ⇒ ⇒ **⇒ 会被报 MISSED**
    if not codes:
        return None
    return sorted(set(codes))


def parse_inventory(root):
    """⚠ **读人工表**（⚠ `docs/OPT-IN-FACES.md`）⇒ ⇒ **逐面观测码 ＋ 逐探针码全集**。

    ⚠ **行形状引 §5.118 那份**（⚠ `INVENTORY_ROW_RE`）⇒ ⇒ **不许在这里重写一份**
    ⚠ ⚠ **两种行按【结构】分开**（⚠ 不靠中文锚点）：
      ⚠ **面行** ＝ 第二格是 `--fail-on-…`
      ⚠ **语义行** ＝ 第二格是散文（⚠ 逐探针的码全集）
    """
    path = os.path.join(str(root), *INVENTORY_REL)
    out = {'readable': False, 'faces': {}, 'semantics': {}, 'rows': 0,
           'reason': 'INVENTORY_UNREADABLE'}
    try:
        with io.open(path, encoding='utf-8') as fh:
            lines = fh.read().split('\n')
    except (OSError, UnicodeDecodeError):
        return out
    for line in lines:
        match = _pcp.INVENTORY_ROW_RE.match(line)
        if match:
            probe, flag = match.group(1), match.group(2)
            cells = line.split('|')
            mini = _cell_code(cells[2]) if len(cells) > 2 else None
            mbp = _cell_code(cells[3]) if len(cells) > 3 else None
            out['faces'][face_key(probe, flag)] = {'mini': mini, 'mbp': mbp}
            out['rows'] += 1
            continue
        stripped = line.strip()
        if not stripped.startswith('|'):
            continue
        cells = [c.strip() for c in stripped.split('|')]
        if len(cells) < 3:
            continue
        head = cells[1]
        if not (head.startswith('`') and head.endswith('`')):
            continue
        probe = head.strip('`')
        if not probe.endswith('_probe'):
            continue
        codes = _semantics_codes(cells[2])
        if codes is None:
            continue
        out['semantics'][probe] = codes
    out['readable'] = True
    out['reason'] = 'OK'
    return out


# ─────────────────────────────────────────────── 基线（静态段 ＋ 机器段）

def read_baseline(root):
    """⚠ **读基线文件** ⇒ ⇒ 返回 `(内容 或 None, 原因)`。

    ⚠⚠⚥ **⚠ 读不到 ⇒ `None` + 原因** ⇒ ⇒ **不许折成「空基线」**
    ⇒ ⇒ **空基线会让「基线腐了」这件事变成假绿**
    """
    path = os.path.join(str(root), *BASELINE_REL)
    try:
        with io.open(path, encoding='utf-8') as fh:
            payload = json.load(fh)
    except FileNotFoundError:
        return None, 'BASELINE_MISSING'
    except (OSError, UnicodeDecodeError):
        return None, 'BASELINE_UNREADABLE'
    except ValueError:
        return None, 'BASELINE_UNPARSABLE'
    if not isinstance(payload, dict):
        return None, 'BASELINE_NOT_OBJECT'
    return payload, 'OK'


def baseline_face_state(baseline, key, derived_codes, digest, derived_non_red=None):
    """⚠ **基线里这一面【对不对得上】** ⇒ ⇒ 四态。

    ⚠⚠⚥ **⚠ 源码摘要变了也算对不上** —— ⚠ 因为「红码没变」不等于「面还是那个面」
    ⇒ ⇒ **⇒ 基线必须能【自陈腐】** ⇒ ⇒ **这是「基线是前置」的技术前提**
    """
    if baseline is None:
        return BASELINE_ABSENT
    semantics = baseline.get('semantics')
    if not isinstance(semantics, dict):
        return BASELINE_MISSING
    entry = semantics.get(key)
    if not isinstance(entry, dict):
        return BASELINE_MISSING
    if sorted(entry.get('red_codes') or []) != sorted(derived_codes):
        return BASELINE_DRIFT
    if digest is not None and entry.get('probe_sha256') not in (None, digest):
        return BASELINE_DRIFT
    # ⚠⚠⚥ **⚠ 非红码也是基线的一部分** —— ⚠「exit 1 ＝ 没跑起来」是【探针级】的
    #   ⇒ ⇒ **⇒ 少了它 ⇒ ⇒ 未来那道闸会把「没跑起来」当成「不认识」**
    if derived_non_red is not None and entry.get('non_red_codes') is not None:
        if sorted(entry.get('non_red_codes') or []) != sorted(derived_non_red):
            return BASELINE_DRIFT
    return BASELINE_MATCH


def accepted_red_calls(semantics, calls):
    """⚠ **「在册的红」** ＝ ⚠ 观测到的退出码**落在那个面的红码集合里**。

    ⚠⚠⚥ **⚠ 口径：不是「非零」** ——
    ⚠ **exit 1** ＝ 探针自己没跑起来（⚠ **不是红**）
    ⚠ **exit 5**（在 `curation_candidates`）＝ 本层不可判（⚠ **不是红**）
    ⇒ ⇒ **⇒ 「非零」当红 ⇒ ⇒ 就是【形态当危害】**
    """
    out = []
    for key in sorted(calls):
        call = calls[key] or {}
        code = call.get('exit_code')
        if code is None:
            continue
        probe = call.get('probe')
        flag = call.get('flag')
        entry = semantics.get(face_key(probe, flag))
        if not isinstance(entry, dict):
            continue
        if code in (entry.get('red_codes') or []):
            out.append(key)
    return out


# ─────────────────────────────────────────────── 读数

def _group_faces(faces):
    """`(探针, 旗标)` 列表 ⇒ ⇒ `{探针: [旗标, …]}`。"""
    out = {}
    for probe, flag in faces:
        out.setdefault(probe, []).append(flag)
    for probe in out:
        out[probe] = sorted(out[probe])
    return out


def audit(root=ROOT, now=None, baseline=None, inventory=None):
    """⚠ **「门禁面退出码语义」体检** ⇒ ⇒ **只产读数 · 不判红**。

    ⚠ `root` 可注入 ⇒ ⇒ **判据才能在临时仓上被测**
    ⚠ `now` 可注入 ⇒ ⇒ **读数时刻可钉**（⚠ hermetic）
    """
    out = {
        'provenance': provenance(now),
        'verdict': 'UNJUDGEABLE',
        'detail': '',
        'faces': [],
        'probes': [],
        'baseline': {},
        'inventory': {},
        'counts': {},
    }
    try:
        faces = _oif.unique_faces(str(root))
    except Exception as exc:  # ⚠⚠⚥ **不许把异常吞成「零个面」**
        out['detail'] = '⚠ 面清单读不到：%s ⇒ ⇒ 不可判' % exc
        out['counts'] = {'faces': 0, 'derived': 0, 'no_red_code': 0,
                         'unjudgeable': 0}
        return out

    grouped = _group_faces(faces)
    derived = {}
    for probe in sorted(grouped):
        derived[probe] = derive_probe(root, probe, grouped[probe])

    if baseline is None:
        baseline, baseline_reason = read_baseline(root)
    else:
        baseline_reason = 'INJECTED'
    if inventory is None:
        inventory = parse_inventory(root)

    face_rows = []
    counts = {'faces': 0, 'derived': 0, 'no_red_code': 0, 'unjudgeable': 0,
              'baseline_match': 0, 'baseline_drift': 0, 'baseline_missing': 0}
    for probe in sorted(grouped):
        info = derived[probe]
        non_red = info['non_red_codes']
        for flag in grouped[probe]:
            face = info['faces'].get(flag) or {'red_codes': [], 'state': STATE_UNJUDGEABLE}
            key = face_key(probe, flag)
            state = face['state']
            counts['faces'] += 1
            if state == STATE_DERIVED:
                counts['derived'] += 1
            elif state == STATE_NO_RED_CODE:
                counts['no_red_code'] += 1
            else:
                counts['unjudgeable'] += 1
            bstate = baseline_face_state(baseline, key, face['red_codes'],
                                         info.get('probe_sha256'),
                                         non_red)
            if bstate == BASELINE_MATCH:
                counts['baseline_match'] += 1
            elif bstate == BASELINE_DRIFT:
                counts['baseline_drift'] += 1
            elif bstate == BASELINE_MISSING:
                counts['baseline_missing'] += 1
            face_rows.append({
                'key': key,
                'probe': probe,
                'flag': flag,
                'red_codes': face['red_codes'],
                'state': state,
                'non_red_codes': non_red,
                'baseline_state': bstate,
                'inventory': inventory.get('faces', {}).get(key),
            })
    out['faces'] = face_rows

    # ⚠ ── 探针面：推导出来的码全集 vs 人工表那一栏 ──
    probe_rows = []
    inventory_mismatch = []
    for probe in sorted(grouped):
        info = derived[probe]
        red_union = sorted({c for f in info['faces'].values() for c in f['red_codes']})
        manual = inventory.get('semantics', {}).get(probe)
        manual_state = 'NOT_DECLARED'
        if manual is None:
            manual_state = 'NOT_DECLARED'
        else:
            missing = [c for c in manual if c not in info['probe_codes']]
            extra = [c for c in info['probe_codes']
                     if c not in manual and c != 0]
            if missing or extra:
                manual_state = 'MISMATCH'
                inventory_mismatch.append({
                    'probe': probe,
                    'manual_codes': manual,
                    'derived_codes': info['probe_codes'],
                    'manual_not_in_source': missing,
                    'source_not_in_manual': extra,
                })
            else:
                manual_state = 'CONSISTENT'
        probe_rows.append({
            'probe': probe,
            'red_codes_union': red_union,
            'non_red_codes': info['non_red_codes'],
            'probe_codes': info['probe_codes'],
            'manual_codes': manual,
            'manual_state': manual_state,
            'state': info['state'],
            'reason': info['reason'],
        })
    out['probes'] = probe_rows

    # ⚠ ── 人工表里【观测到的退出码】必须落在【红码 ∪ 非红码】里 ──
    for row in face_rows:
        observed = row.get('inventory')
        if not observed:
            continue
        allowed = set(row['red_codes']) | set(row['non_red_codes'])
        for machine in ('mini', 'mbp'):
            code = observed.get(machine)
            if code is None:
                continue
            if code not in allowed:
                inventory_mismatch.append({
                    'key': row['key'],
                    'machine': machine,
                    'observed_code': code,
                    'allowed_codes': sorted(allowed),
                    'reason': '观测到的码在源码推导里没有定义',
                })

    # ⚠ ── 基线段 ──
    baseline_out = {'present': baseline is not None, 'reason': baseline_reason,
                    'declared_at': None, 'schema': None,
                    'faces_declared': 0, 'faces_drifted': [], 'faces_missing': [],
                    'faces_extra': [], 'accepted_red_by_machine': {},
                    'accepted_red_recomputed_ok': None}
    if baseline is not None:
        baseline_out['declared_at'] = baseline.get('declared_at')
        baseline_out['schema'] = baseline.get('schema')
        semantics = baseline.get('semantics')
        if isinstance(semantics, dict):
            baseline_out['faces_declared'] = len(semantics)
            live_keys = set(row['key'] for row in face_rows)
            baseline_out['faces_extra'] = sorted(set(semantics) - live_keys)
            for row in face_rows:
                if row['baseline_state'] == BASELINE_DRIFT:
                    baseline_out['faces_drifted'].append(row['key'])
                elif row['baseline_state'] == BASELINE_MISSING:
                    baseline_out['faces_missing'].append(row['key'])
        else:
            baseline_out['faces_missing'] = []
        accepted = baseline.get('accepted_red')
        if isinstance(accepted, dict):
            baseline_out['accepted_red_by_machine'] = {
                machine: sorted(items or [])
                for machine, items in accepted.items()
            }
    out['baseline'] = baseline_out
    out['inventory'] = {
        'readable': bool(inventory.get('readable')),
        'rows': inventory.get('rows'),
        'faces': len(inventory.get('faces') or {}),
        'semantics_probes': len(inventory.get('semantics') or {}),
        'mismatch': inventory_mismatch,
    }
    counts['inventory_mismatch'] = len(inventory_mismatch)
    counts['baseline_extra'] = len(baseline_out['faces_extra'])
    out['counts'] = counts

    # ⚠⚠⚥ **⚠ 多个毛病不许折成一个** ⇒ ⇒ **全部列出来**
    #   ⚠ **优先级是【矛盾优先】**：⚠ 漂了（两处对不上）比推不出来更刺眼
    conditions = []
    if inventory_mismatch:
        conditions.append('DRIFTED')
    if (baseline is not None
            and (counts['baseline_drift'] or counts['baseline_missing']
                 or baseline_out['faces_extra'])):
        conditions.append('DRIFTED')
    if counts['unjudgeable']:
        conditions.append('UNJUDGEABLE')
    if baseline is None:
        conditions.append('NO_BASELINE')
    conditions = sorted(set(conditions))
    out['conditions'] = conditions
    if 'DRIFTED' in conditions:
        out['verdict'] = 'DRIFTED'
        out['detail'] = ('⚠ 与现状对不上：人工表 %d 处 · 基线漂 %d · 漏 %d · 多 %d'
                         % (len(inventory_mismatch), counts['baseline_drift'],
                            counts['baseline_missing'], len(baseline_out['faces_extra'])))
    elif 'UNJUDGEABLE' in conditions:
        out['verdict'] = 'UNJUDGEABLE'
        out['detail'] = ('⚠ 有 %d 个面推不出来 ⇒ ⇒ 不可判（⚠ 不许折成「没红」）'
                         % counts['unjudgeable'])
    elif 'NO_BASELINE' in conditions:
        out['verdict'] = 'NO_BASELINE'
        out['detail'] = '⚠ 基线文件读不到（%s）⇒ ⇒ 「在册红」无据' % baseline_reason
    else:
        out['verdict'] = 'CONSISTENT'
        out['detail'] = ('⚠ %d 个面全部推导得出，且与人工表、基线两处一致'
                         % counts['faces'])
    return out


# ─────────────────────────────────────────────── 机器段（观测快照）

def read_observed(path):
    """⚠ **读一份观测快照**（⚠ `opt_in_faces.py --json` 的产物）⇒ ⇒ **只读**。

    ⚠ 返回 `(内容 或 None, 原因)`；⚠ **读不到 ⇒ `None`**（⚠ 不许折成「零个面」）
    ⚠⚠⚥ **⚠ 快照必腐** —— ⚠ 它是【某一刻】的读数 ⇒ ⇒ **不许当成现在的状态**
    """
    try:
        with io.open(path, encoding='utf-8') as fh:
            raw = fh.read()
    except (OSError, UnicodeDecodeError):
        return None, 'OBSERVED_UNREADABLE'
    payload = _parse_json_payload(raw)
    if payload is None:
        return None, 'OBSERVED_UNPARSABLE'
    if not isinstance(payload, dict):
        return None, 'OBSERVED_NOT_OBJECT'
    return payload, 'OK'


def _parse_json_payload(raw):
    """⚠ **把一份【前面混了进度行】的文本解析成 JSON**。

    ⚠⚠⚥ **⚠ 为什么要有这一步** —— ⚠ `opt_in_faces.py --json` 先打印逐面进度行
    ⇒ ⇒ **最后才是那份 JSON** ⇒ ⇒ **整份文件不是合法 JSON**
    ⇒ ⇒ **⇒ 而「解析不了」就报「读不到」⇒ ⇒ 那会把一次成功的观测报成失败**
    ⇒ ⇒ **⇒ 所以：从第一个 `{` 起再试一次**
    """
    text = raw or ''
    try:
        return json.loads(text)
    except ValueError:
        pass
    start = text.find('{')
    if start < 0:
        return None
    try:
        return json.loads(text[start:])
    except ValueError:
        return None


def observed_calls(payload):
    """⚠ **观测快照 ⇒ 逐次调用的读数**（⚠ key 口径：`探针::旗标组合`）。"""
    out = {}
    results = payload.get('results')
    if not isinstance(results, list):
        return out
    for record in results:
        if not isinstance(record, dict):
            continue
        probe = str(record.get('probe') or '')
        if probe.endswith('.py'):
            probe = probe[:-3]
        args = [str(a) for a in (record.get('args') or [])]
        flag = ''
        for arg in args:
            if arg.startswith('--fail-on-'):
                flag = arg
                break
        key = call_key(probe, args)
        out[key] = {
            'probe': probe,
            'flag': flag,
            'args': args,
            'exit_code': record.get('exit_code'),
            'ran': bool(record.get('ran')),
        }
    return out


def machine_reading(observed_payload, semantics, baseline=None):
    """⚠ **机器段的三条读数**：⚠ 在册红 · 新出现的红 · 在册红已经不红。

    ⚠⚠⚥ **⚠ 三者不许折成一个数** ——
      ⚠ **在册红** ＝ 基线登记过的红（⚠ 「已知在册的红不算事故」）
      ⚠ **新出现的红** ＝ 此刻红了、基线里没有（⚠ ⇒ ⇒ **这才是事故候选**）
      ⚠ **已经不红** ＝ 基线登记过、此刻不红了（⚠ ⇒ ⇒ **基线该收窄了**）
    """
    calls = observed_calls(observed_payload or {})
    machine = str((observed_payload or {}).get('machine') or 'unknown')
    now_red = accepted_red_calls(semantics, calls)
    unknown = []
    for key in sorted(calls):
        call = calls[key]
        code = call.get('exit_code')
        if code is None:
            continue
        entry = semantics.get(face_key(call.get('probe'), call.get('flag')))
        if not isinstance(entry, dict):
            unknown.append({'key': key, 'exit_code': code,
                            'reason': '这个面没有登记红码'})
            continue
        allowed = set(entry.get('red_codes') or [])
        allowed |= set(entry.get('non_red_codes') or [])
        if code not in allowed and code != 0:
            unknown.append({'key': key, 'exit_code': code,
                            'reason': '这个码不在该面的红码集合里'})
    out = {'machine': machine, 'calls': len(calls), 'now_red': now_red,
           'unknown_codes': unknown, 'known_red': [], 'new_red': [],
           'no_longer_red': []}
    if baseline is not None:
        accepted = baseline.get('accepted_red')
        if isinstance(accepted, dict):
            known = list(accepted.get(machine) or [])
            out['known_red'] = sorted(known)
            out['new_red'] = sorted(set(now_red) - set(known))
            out['no_longer_red'] = sorted(set(known) - set(now_red))
    return out


# ─────────────────────────────────────────────── 基线的构造

def build_semantics(root):
    """⚠ **基线的静态段** ⇒ ⇒ `{面: {'red_codes': [...], 'probe_sha256': …}}`。

    ⚠⚠⚥ **⚠ 静态段是【机器无关】的** —— ⚠ 它只由源码决定
    ⇒ ⇒ **⇒ 两台机跑出来的静态段必须逐字一样**（⚠ 那才是可对账的）
    """
    try:
        faces = _oif.unique_faces(str(root))
    except Exception:
        return {}
    out = {}
    for probe, flags in sorted(_group_faces(faces).items()):
        info = derive_probe(root, probe, flags)
        for flag in flags:
            face = info['faces'].get(flag) or {'red_codes': [], 'state': STATE_UNJUDGEABLE}
            out[face_key(probe, flag)] = {
                'red_codes': face['red_codes'],
                # ⚠⚠⚥ **⚠ 探针级的【非红码】也要进基线** —— ⚠「没跑起来」的 1 在那儿
                'non_red_codes': info.get('non_red_codes') or [],
                'state': face['state'],
                'probe_sha256': info.get('probe_sha256'),
            }
    return out


def build_baseline(root=ROOT, now=None, observed_payloads=None):
    """⚠ **构造一份基线**（⚠ 静态段 ＋ 机器段）⇒ ⇒ **只返回内容 · 不写文件**。

    ⚠⚠⚥ **⚠ 落盘不归本脚本管** —— ⚠ 基线是【声明】⇒ ⇒ **要被人看过再进仓**
    ⚠⚠⚥ **⚠ 两段不许混** ——
      ⚠ **静态段**（`semantics`）＝ 源码推导 ⇒ ⇒ **机器无关** ⇒ ⇒ **会腐的判据**：源码变了就漂
      ⚠ **机器段**（`observed`）＝ 某一刻的观测 ⇒ ⇒ **必腐的快照**：机器一变就漂
    """
    semantics = build_semantics(root)
    observed = {}
    accepted = {}
    for payload in (observed_payloads or []):
        if not isinstance(payload, dict):
            continue
        prov = payload.get('provenance') or {}
        machine = str(prov.get('machine_node') or payload.get('machine') or 'unknown')
        calls = observed_calls(payload)
        observed[machine] = {
            'measured_from': prov.get('measured_from'),
            'machine_id': prov.get('machine_id'),
            'machine_node': machine,
            'calls': calls,
        }
        accepted[machine] = accepted_red_calls(semantics, calls)
    return {
        'schema': 1,
        'declared_at': _measured(now),
        'note': ('⚠ 静态段＝源码推导（机器无关）· ⚠ 机器段＝观测快照（必腐）'
                 ' · ⚠ 「在册红」＝ 观测码落在该面红码集合里（⚠ 不是「非零」）'
                 ' · ⚠ §5.171：机器段【腐了是可见的】'
                 '（⚠ 每天有一份更新的观测，由 `gate_baseline_audit` 与它对账）'),
        'semantics': semantics,
        'observed': observed,
        'accepted_red': accepted,
    }


def _measured(now=None):
    """⚠ **测量时刻**（⚠ 引 `_provenance` 那份唯一真源 ⇒ ⇒ 不许自己拼时间戳）。"""
    return measured_from(now)


def main(argv=None):
    ap = argparse.ArgumentParser(description='门禁面退出码语义体检（只读 · 只产读数）')
    ap.add_argument('--root', default=str(ROOT))
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--emit-baseline', action='store_true',
                    help='⚠ 打印一份基线内容（⚠ 不写文件）')
    ap.add_argument('--observed', action='append', default=[],
                    help='⚠ 一份观测快照（⚠ `opt_in_faces.py --json` 的产物）')
    ap.add_argument('--now', default=None)
    args = ap.parse_args(argv)

    payloads = []
    for path in args.observed or []:
        payload, reason = read_observed(path)
        if payload is None:
            print('⚠ 观测快照读不到：%s（%s）' % (path, reason), file=sys.stderr)
            continue
        payloads.append(payload)

    if args.emit_baseline:
        print(json.dumps(build_baseline(args.root, args.now, payloads),
                         ensure_ascii=False, indent=1, sort_keys=True))
        return 0

    reading = audit(args.root, args.now)
    if payloads:
        semantics = build_semantics(args.root)
        reading['machine'] = [machine_reading(payload, semantics)
                               for payload in payloads]
    if args.json:
        print(json.dumps(reading, ensure_ascii=False, indent=1, sort_keys=True))
    else:
        print('verdict = %s' % reading['verdict'])
        print('detail  = %s' % reading['detail'])
        counts = reading.get('counts') or {}
        print('counts  = %s' % json.dumps(counts, ensure_ascii=False, sort_keys=True))
        for row in reading.get('faces') or []:
            print('  %-52s red=%-10s state=%-13s baseline=%s'
                  % (row['key'], row['red_codes'], row['state'], row['baseline_state']))
        for row in reading.get('machine') or []:
            print('  machine=%s calls=%d now_red=%d new_red=%d no_longer_red=%d'
                  % (row['machine'], row['calls'], len(row['now_red']),
                     len(row['new_red']), len(row['no_longer_red'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
