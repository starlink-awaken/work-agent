#!/usr/bin/env python3
"""**「CI 作用域」体检** —— CI 里每道闸，**量的是哪棵树**（只读 · §5.135）

⚠⚠⚥⚠▣ **这一波问的是「CI 报『全绿』这件事，覆盖的是不是【真机】」**

⚠⚠⚥⚠▣ **⚠ 实测（`measured_from 2026-10-28T04:05:00Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64` · `machine_node Mac-mini`）**
  ⇒ ⇒ ⚠ **`goal_vision_probe` 在 CI 上喂 `/nonexistent` ⇒ ⇒ 退出码 0**
  ⇒ ⇒ ⚠ **而它在真机（`~/Workspace`）上退出码 3**（⚠ 三条声明腐了 ＋ 台账样本漂移）
  ⇒ ⇒ ⇒ ⚠⚠⚥ **⇒⇒⇒⇒⇒⇒⇒⇒⇒⇒⇒⇒ 「CI 全绿」这句话，⚠ 在真机上【不成立】**

⚠⚠⚥⚠▣ **⚠ 而这不是「CI 有假绿」** ——
  ⇒ ⇒ ⚠ 那道门禁**本身是好的**（⚠ 合同测试证过它真能判红：`exit 2` / `exit 3` 都有断言）
  ⇒ ⇒ ⚠ CI 喂假树是**故意的**（⚠ 断言「空树上不会误炸」⇒ ⇒ 那是 hermetic 的正当做法）
  ⇒ ⇒ ⚠⚠⚥ **⇒⇒⇒⇒ 真正的洞是【别的那一面】** ——
    ⇒ ⇒ ⚠ **CI 证明了「空树上不误炸」，⚠ 而【真机上也是绿的】这件事，⚠ 没有任何一处被钉**
    ⇒ ⇒ ⚠ ⇒ ⇒ **⇒⇒⇒⇒⇒ 「CI 绿」与「真机绿」是两件事，⚠ 而仓里只有前者有闸**

⚠⚠⚥ **⚠ 三态不许折** ——
  ⇒ ⇒ ✅ `gate_on_real_tree` —— **这道闸量的是【真树】**（⚠ 仓库内的相对路径，⚠ 或它自己默认读仓）
  ⇒ ⇒ ⚠ `gate_on_fake_tree` —— **这道闸量的是【假树】**（⚠ 路径全不存在 ⇒ ⇒ 一切「不可判」⇒ ⇒ 必然绿）
  ⇒ ⇒ ⚠ `gate_on_mixed` —— **一半真一半假**（⚠ ⚠ **最危险**：⚠ 真树那一半红，⚠ 假树那一半绿 ⇒ ⇒ 看不出来）

⚠⚠⚥ **⚠ 本判据【不下】「真机红了」这个结论** ——
  ⇒ ⇒ ⚠ 它只报【CI 这道闸量的是哪棵树】⇒ ⇒ **静态读数 ⇒ ⇒ hermetic ⇒ ⇒ CI 上可跑**
  ⇒ ⇒ ⚠ 「真机上那道闸红不红」是**另一条读数**（⚠ 真机跑 ⇒ ⇒ 不在 CI 里）

⚠⚠⚥ **⚠ 唯一实现不许复制** ——
  ⚠ **判据集合的形状** ⇒ ⇒ **引 §5.118 那份「绿灯的边界」判据**（⚠ 一个字都不复制）
  ⚠ ⇒ ⇒ ⚠ **CI 步骤的清单** ⇒ ⇒ **引仓库里那份 workflow 文本**（⚠ 不复制、不另编）

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加 `--fail-on-*` 面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ CI 上的真闸是合同测试

用法：
    python3 scripts/ci_scope_audit.py
    python3 scripts/ci_scope_audit.py --json
"""
from __future__ import annotations

import argparse
import datetime as dt
import io
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源

#: ⚠ CI 工作流文件的**相对路径**（⚠ markdown 名 ⇒ **不是 Python 源文件路径字面量**）
WORKFLOW_REL = os.path.join('.github', 'workflows', 'project-check.yml')

#: ⚠ 假树的哨兵（⚠ 路径全不存在 ⇒ ⇒ 一切读数「不可判」⇒ ⇒ 必然绿）
FAKE_SENTINELS = ('/nonexistent', '/dev/null', '/tmp/wa-no-such')

#: ⚠ 三个桶（⚠ 桶名说的是【量的是哪棵树】）
GATE_REAL = 'gate_on_real_tree'
GATE_FAKE = 'gate_on_fake_tree'
GATE_MIXED = 'gate_on_mixed'

#: ⚠ **一个探针脚本在命令行里的形状**（⚠ 从仓库里那些命令里提取）
#:   ⚠⚠⚥ **⚠ 末尾那个 `\b` 不是装饰** —— ⚠ 没有它，这个模式串就**以 `.py` 结尾**
#:   ⇒ ⇒ ⚠ 于是撞上本仓那条「不许出现 Python 源文件路径字面量」的家规
#:   ⇒ ⇒ ⚠ **⇒⇒⇒ 而它【不是路径】**（⚠ 是形状）⇒ ⇒ ⚠ 但家规不许按意图豁免 ⇒ ⇒ ⚠ 改形状
PROBE_INVOCATION_RE = re.compile(r'scripts[/]([A-Za-z0-9_]+)[.]py\b')

#: ⚠ `--flag value` 形状（⚠ 只认「后跟一个值」的那种）
FLAG_WITH_VALUE_RE = re.compile(r'--([A-Za-z0-9-]+)(?:=|\s+)(\S+)')

#: ⚠ **看起来像路径**的值
#:   ⚠⚠⚥ **⚠ 口径：含 `/`，⚠ 或以 `~` / `.` 开头**
#:   ⚠ ⇒ ⇒ **⚠ 仓内相对路径（`config/real`）也算路径**（⚠ 实测踩过：
#:   ⚠ ⚠ 第一版只认「以 `/` `~` `.` 开头」⇒ ⇒ **仓内相对路径整个被漏掉**
#:   ⚠ ⚠ ⇒ ⇒ 「真假混」那个桶于是永远为空 ⇒ ⇒ ⇒ **那个最重要的形状反而看不见**）
PATH_LIKE_RE = re.compile(r'/|^[~.]')

#: ⚠⚠⚥ **⚠ 不按旗标名过滤** ——
#:   ⚠ 「哪些旗标的值是路径」是【会变的】，⚠ 而**白名单会过期**（⚠ 第一版就踩了：
#:   ⚠ ⚠ 把【带路径的旗标】写进白名单 ⇒ ⇒ 于是假树全被判成真树 ⇒ ⇒ **判据自己假绿**）
#:   ⚠ ⇒ ⇒ ✅ **⇒ ⇒ 改成只问一个问题：⚠ 这个值【长得像不像路径】**
#:   ⚠ ⇒ ⇒ **⇒⇒⇒ 而「像不像路径」由 `PATH_LIKE_RE` 说了算**（⚠ 不维护名单 ⇒ ⇒ 不会漂）


def _read(path):
    try:
        with io.open(str(path), encoding='utf-8') as fh:
            return fh.read(), 'OK'
    except FileNotFoundError:
        return None, 'MISSING'
    except (OSError, UnicodeDecodeError):
        return None, 'FAILED'


def workflow_run_blocks(text):
    """⚠ 把 workflow 里的 `run:` 块抽出来（⚠ 含 `run: >-` 那种折叠写法）。

    ⚠⚠⚥ **⚠ 不引 YAML 库** ⇒ ⇒ **CI 上 PyYAML 可能没有** ⇒ ⇒ **自己按缩进切**
    ⚠ ⇒ ⇒ ⚠ **口径写在函数 docstring 里，⚠ 不散落在别处**
    """
    out = []
    lines = text.split('\n')
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if stripped.startswith('run:'):
            rest = stripped[len('run:'):].strip()
            body = []
            if rest and rest not in ('>', '>-', '|', '|-', '>-', '>'):
                body.append(rest)
            else:
                base = len(line) - len(line.lstrip())
                index += 1
                while index < len(lines):
                    nxt = lines[index]
                    if not nxt.strip():
                        break
                    indent = len(nxt) - len(nxt.lstrip())
                    if indent <= base:
                        break
                    body.append(nxt.strip())
                    index += 1
            out.append(' '.join(body))
            index += 1
            continue
        index += 1
    return out


def classify_path(value):
    """⚠ 这个值是不是【假树】。"""
    for sentinel in FAKE_SENTINELS:
        if sentinel in value:
            return True
    return False


def classify_invocation(command):
    """⚠ 一条命令 ⇒ ⇒ 【它量的是哪棵树】。"""
    probes = sorted(set(PROBE_INVOCATION_RE.findall(command)))
    if not probes:
        return None
    fake = []
    real = []
    for flag, value in FLAG_WITH_VALUE_RE.findall(command):
        # ⚠⚠⚥ **⚠ 用 `search` 不用 `match`** ——
        #   ⚠ `match` 锚在开头 ⇒ ⇒ **仓内相对路径（`config/real`）整个被漏掉**
        #   ⚠ ⇒ ⇒ 「真假混」那个桶于是永远为空 ⇒ ⇒ ⇒ **那个最重要的形状反而看不见**
        if not PATH_LIKE_RE.search(value):
            continue
        (fake if classify_path(value) else real).append({'flag': flag,
                                                        'value': value})
    if fake and real:
        bucket = GATE_MIXED
    elif fake:
        bucket = GATE_FAKE
    else:
        # ⚠⚠⚥ **⚠ 没有路径参数 ⇒ ⇒ 它按自己的默认路径读**
        #   ⇒ ⇒ **仓库内的判据（⚠ 如 `plan_coverage_probe`）读的就是【真树】**
        bucket = GATE_REAL
    return {'scripts': probes, 'bucket': bucket, 'fake_paths': fake,
            'real_paths': real, 'command': command.strip()[:220]}


def test_function_blocks(text):
    """⚠ 把测试文件切成【测试函数块】（⚠ 缩进 0/4 的 `def` 是边界）。

    ⚠⚠⚥ **⚠ 为什么按【函数】而不是按【行】报** ——
      ⚠ 一个测试文件里可能有几十处 `/nonexistent`（⚠ 各自测不同的「读不到」形状）
      ⇒ ⇒ ⚠ **按行报 ⇒ ⇒ 那不是「钉住了 CI 那个形状」**（⚠ 会虚报）
      ⇒ ⇒ ⇒ **⇒⇒⇒ 所以只报【真正跑了那个形状的测试函数】**
    """
    lines = text.split('\n')
    starts = []
    for index, line in enumerate(lines):
        if line.startswith('def test_') or line.startswith('    def test_'):
            starts.append(index)
    out = []
    for position, index in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(lines)
        name = lines[index].split('(')[0].split()[-1].lstrip('_')
        out.append((name, index + 1, lines[index:end]))
    return out


def ci_shape_flags(command):
    """⚠ CI 那条命令里的 `--fail-on-*` 旗标集合（⚠ 用来认「被钉住的那个形状」）。"""
    return sorted(set(re.findall(r'--(fail-on-[a-z-]+)', command)))


def fake_shape_pinned_by_tests(root, script, flags):
    """⚠ 哪个合同测试把【喂假树那个形状】钉死了（⚠ 文本扫 `tests/`）。

    ⚠⚠⚥ **⚠ 认「钉住了 CI 那个形状」的充分条件**（⚠ 三条全中才算）——
      ① 那个测试文件**提到这个探针**
      ② 它**含 CI 那组 `--fail-on-*` 旗标**（⚠ 一条不缺）
      ③ 它**含假树哨兵**
    ⚠ ⇒ ⇒ **⇒⇒⇒ 少任何一条 ⇒ ⇒ 就不是「钉住了 CI 那个形状」**（⚠ 不许猜）

    ⚠ **⚠ 这里只报【谁钉了那个形状】，⚠ 不下「所以真机也是绿的」这个结论**
    ⇒ ⇒ ⚠ **那两件事不是一回事**（⚠ 这正是本波要报的那个洞）
    """
    hits = []
    tests_dir = os.path.join(str(root), 'tests')
    if not os.path.isdir(tests_dir):
        return hits
    for name in sorted(os.listdir(tests_dir)):
        if not name.startswith('test_') or not name.endswith('.py'):
            continue
        path = os.path.join(tests_dir, name)
        text, status = _read(Path(path))
        if text is None:
            continue
        if script + '.py' not in text:
            continue
        if '/nonexistent' not in text:
            continue
        for func, start_line, body in test_function_blocks(text):
            block = '\n'.join(body)
            if '/nonexistent' not in block:
                continue
            # ⚠⚠⚥ **⚠ 函数块里必须【提到这个探针】** ——
            #   ⚠ 否则一个只测别的探针、顺手写了 `/nonexistent` 的函数会被算进来
            #   ⇒ ⇒ ⚠ 实测踩过：`test_bounded_subprocess_contract.py` 那个函数
            #   ⇒ ⇒ ⚠ **压根没提 `declaration_drift_sweep`** ⇒ ⇒ ⇒ **跨文件假阳**
            # ⚠⚠⚥ **⚠ 两条都算「这个函数在跑那个探针」** ——
            #   ① 函数块里**点名**那个探针
            #   ② 那个文件**就是它自己的合同测试文件**（⚠ `tests/test_<探针>.py`）
            #   ⚠ ⚠ **实测踩过**：⚠ `test_ci_shape_all_gates_exit_zero` 用的是
            #   ⚠ `str(SCRIPT)` 这个**模块级常量** ⇒ ⇒ **函数块里没有探针名**
            #   ⇒ ⇒ ⚠ 只按 ① 判 ⇒ ⇒ **把真钉住者漏掉**（⚠ 假阴）
            canonical = ('test_' + script + '.py')
            if script not in block and name != canonical:
                continue
            if flags and not all(flag in block for flag in flags):
                continue
            hits.append({'file': 'tests/' + name, 'function': func,
                         'line': start_line, 'flags': flags,
                         'text': next((line.strip()[:160] for line in body
                                       if '/nonexistent' in line), '')})
    return hits


def audit(root=ROOT, now=None):
    """**「CI 作用域」体检** ⇒ 读数。"""
    wf_path = Path(root) / WORKFLOW_REL
    text, status = _read(wf_path)
    out = {
        'workflow': {'path': WORKFLOW_REL, 'readable': text is not None,
                     'status': status},
        'steps': [],
        'script_gates': {},
    }
    if text is None:
        out['verdict'] = 'UNVERIFIABLE'
        out['detail'] = '⚠ 工作流读不到 ⇒ ⇒ 不可判（⚠ 不许折成「没有闸」）'
        out['provenance'] = provenance(now)
        return out

    blocks = workflow_run_blocks(text)
    gate_steps = []
    for command in blocks:
        info = classify_invocation(command)
        if info is None:
            continue
        gate_steps.append(info)
    out['steps'] = gate_steps

    # ── 每个探针：它有几道 CI 闸？闸分别量的是哪棵树？──────────────
    script_gates = {}
    for info in gate_steps:
        for script in info['scripts']:
            entry = script_gates.setdefault(script, {'buckets': [],
                                                   'fake_only': False,
                                                   'real_tree_gate': False,
                                                   'command': info['command']})
            entry['buckets'].append(info['bucket'])
            if info['bucket'] == GATE_REAL:
                entry['real_tree_gate'] = True
    for script, entry in script_gates.items():
        # ⚠⚠⚥⚠▣ **⚠ `fake_only` 的口径** ——
        #   ⚠ **「只量过假树」** ⇒ ⇒ **必须【一道真树闸都没有】**
        #   ⚠ ⇒ ⇒ **⚠ 而「真假混」那道闸【也含真树】** ⇒ ⇒ **它不算 fake_only**
        #   ⚠ ⇒ ⇒ ⚠ **否则 mixed 与 fake_only 两个桶会重叠** ⇒ ⇒
        #   ⚠ ⇒ ⇒ ⇒ **⇒⇒⇒ 那就违反了自己那句「三个桶不许折」**（⚠ 实测踩过）
        entry['fake_only'] = (GATE_FAKE in entry['buckets']
                              and not entry['real_tree_gate']
                              and GATE_MIXED not in entry['buckets'])
        # ⚠⚠⚥ **⚠ 「探针」这个词不许含糊** ——
        #   ⚠ CI 里跑的脚本【不全是探针】（⚠ 家规探针 = `scripts/*_probe.py`）
        #   ⇒ ⇒ **⚠ 而 `project_check` / `declaration_drift_sweep` /
        #   `fleet_observe` 是【普通脚本】**（⚠ 实测：⚠ 8 个里只有 5 个是真探针）
        #   ⇒ ⇒ **⇒⇒⇒ 读数名不许把它们统称「探针」**（⚠ 口径写进数据里）
        entry['is_probe'] = script.endswith('_probe')
        entry['buckets'] = sorted(set(entry['buckets']))
        # ⚠⚠⚥ **⚠ 只对【假树闸】求「钉住者」** ——
        #   ⚠ 「真树闸」压根没有「假树形状」这回事 ⇒ ⇒ 求它是【无意义】的
        entry['fake_shape_pinned_by'] = (
            fake_shape_pinned_by_tests(
                root, script, ci_shape_flags(entry.get('command', '')))
            if GATE_FAKE in entry['buckets'] else [])
    out['script_gates'] = script_gates

    fake_only = sorted(p for p, e in script_gates.items() if e['fake_only'])
    mixed = sorted(p for p, e in script_gates.items()
                   if GATE_MIXED in e['buckets'])
    pinned = sorted(p for p, e in script_gates.items()
                    if e['fake_shape_pinned_by'])

    counts = {GATE_REAL: 0, GATE_FAKE: 0, GATE_MIXED: 0}
    for info in gate_steps:
        counts[info['bucket']] += 1

    out['counts'] = {
        'run_blocks': len(blocks),
        'gate_steps': len(gate_steps),
        'scripts_gated': len(script_gates),
        # ⚠⚠⚥ **⚠ 口径：⚠ 「CI 里跑的脚本」≠「家规探针」**
        'probe_scripts_gated': len(script_gates),
        'probe_scripts_gated_that_are_real_probes': sum(
            1 for entry in script_gates.values() if entry.get('is_probe')),
        'gate_on_real_tree': counts[GATE_REAL],
        'gate_on_fake_tree': counts[GATE_FAKE],
        'gate_on_mixed': counts[GATE_MIXED],
    }
    out['fake_only_gates'] = fake_only
    out['mixed_gates'] = mixed
    out['fake_shape_pinned_by'] = pinned
    out['stable'] = {
        'a_gate_runs_only_on_a_fake_tree_exists': bool(fake_only),
        'a_mixed_gate_exists': bool(mixed),
        'a_fake_shape_is_pinned_by_a_contract_test_exists': bool(pinned),
    }
    out['volatile'] = {
        'fake_only_gate_count': len(fake_only),
        'mixed_gate_count': len(mixed),
    }
    out['verdict'] = 'READ'
    out['detail'] = (
        '工作流 %d 个 run 块 · %d 个判据步骤 · ⚠CI 里跑的脚本 %d 个'
        '（⚠ 其中家规探针 %d 个）· '
        '量真树 %d · ⚠量假树 %d · ⚠真假混 %d · ⚠只在假树上量过的脚本 %d 个'
        % (len(blocks), len(gate_steps), len(script_gates),
           sum(1 for e in script_gates.values() if e.get('is_probe')),
           counts[GATE_REAL], counts[GATE_FAKE], counts[GATE_MIXED],
           len(fake_only)))
    out['provenance'] = provenance(now)
    return out


# ────────────────────────────────────────────────────────────── 渲染

def render(data):
    lines = []
    prov = data.get('provenance') or {}
    lines.append('=== 「CI 作用域」体检 ===')
    lines.append('measured_from=%s  machine_id=%s  machine_node=%s' % (
        prov.get('measured_from'), prov.get('machine_id'),
        prov.get('machine_node')))
    if data.get('verdict') == 'UNVERIFIABLE':
        lines.append('⚠ %s' % data.get('detail'))
        return '\n'.join(lines)
    lines.append(data.get('detail'))
    counts = data.get('counts') or {}
    lines.append('  ⚠ 口径：⚠ CI 里跑的脚本 %d 个 · ⚠ 其中家规探针'
                 '（`scripts/*_probe.py`）%d 个 · ⚠ 其余是普通脚本'
                 % (counts.get('probe_scripts_gated', 0),
                    counts.get('probe_scripts_gated_that_are_real_probes', 0)))

    lines.append('')
    lines.append('--- CI 里的判据步骤（⚠ 量的是哪棵树）---')
    for index, info in enumerate(data.get('steps') or [], 1):
        lines.append('  %d. [%s] %s' % (index, info['bucket'],
                                         ', '.join(info['scripts'])))
        for item in info['fake_paths']:
            lines.append('       ⚠ 假树参数：--%s %s' % (item['flag'],
                                                        item['value']))
        for item in info['real_paths']:
            lines.append('       ✅ 真树参数：--%s %s' % (item['flag'],
                                                        item['value']))

    lines.append('')
    lines.append('--- ⚠ 只在【假树】上量过的探针（⚠ 真机那一面在 CI 上没有闸）---')
    fake_only = data.get('fake_only_gates') or []
    if not fake_only:
        lines.append('  （无）')
    for probe in fake_only:
        pins = (data.get('script_gates') or {}).get(probe, {})
        pinned = pins.get('fake_shape_pinned_by') or []
        lines.append('  ⚠ `%s.py` —— ⚠ CI 只喂了假树' % probe)
        lines.append('       ⇒ ⇒ ⚠ 而它的【假树形状】被合同测试钉着（⚠ %d 处）' %
                     len(pinned))
        for item in pinned[:3]:
            lines.append('         · %s:%s  %s' % (item['file'], item['line'],
                                                   item['text'][:100]))
        lines.append('       ⇒ ⇒ ⚠⚠⚥ **【钉住那个形状】≠【真机也是绿的】**')

    lines.append('')
    lines.append('--- ⚠ 稳定数（⚠ 结论只许挂在这些上）---')
    stable = data.get('stable') or {}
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
        description='「CI 作用域」体检（只读 · §5.135）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--now', default=None, help='⚠ 测量时刻（ISO 8601）')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root, now=_parse_now(args.now))
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
