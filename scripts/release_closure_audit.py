#!/usr/bin/env python3
"""**发布清单的依赖闭包 ⇄ 发布物可加载性 审计**（只读 · §5.125）。

2026-10-31：候选清单已加入 `_bounded_read.py` 和 `_plist_reader.py`；下述缺口及清单数量是历史观察，当前以审计结果为准。

⚠⚠⚥⚠▣ **这一波问的是「照现在这份清单发布，发布出来的那份，跑起来吗」** ——

⚠ **§5.123 证明了「发布器忠实搬了清单那 12 个文件」**（⚠ 发布器本身是对的）
⚠ **⇒ ⇒ ⚠ 而「发布器忠实」并不推出「发布物能被加载」**
⚠ **⇒ ⇒ ⚠ 实测（2026-10-27 · `measured_from 2026-10-27T23:41Z` · `machine_id Mac-mini-Darwin-27.0.0-arm64`）** ——
⚠ **`scripts/model_gateway_probe.py`（在清单里）import `scripts/_bounded_read.py`**
⚠ **⇒ ⇒ ⚠ 而 `_bounded_read.py` 【不在清单里】**（⚠ 它是 §5.113/§5.114/§5.115 的**唯一真源**）
⚠ **⇒ ⇒ ⚠ 隔离模拟：按清单那 12 个文件原样发布 ⇒ `ModuleNotFoundError: No module named '_bounded_read'`**
⚠ **⇒ ⇒ ⚠ 所以【照现在这份清单发布，发布出来的那份是坏的】**

⚠⚠⚥⚠▣ **⚠ 而清单与债台账是两份互不相干的登记** ——
⚠ **清单说「哪些文件会被发出去」；债台账说「哪些处是登记在案的债」**
⚠ **⇒ ⇒ ⚠ 它们的交集 ＝ 【每次发布都会带出去的债】**
⚠ **⇒ ⇒ ⚠ 实测：`ops/studio/agent_support.py`（在清单里）带 4 处登记在案的无界等待**

⚠⚠⚥⚠▣ **⚠ 危害要单独说（推广规则第三百零二版）** ——
⚠ **⚠ 此刻还没被触发**：⚠ **已发布的那份（`be0d7cac5278`）压根没有 `scripts/` 目录**
⚠ **⇒ ⇒ ⚠ 那 12 个文件一个都没发出去；⚠ 而 §5.122 的一跳可达 ＝ 空 ⇒ 没有调度跑它**
⚠ **⇒ ⇒ ⚠ 风险在【下一次发布】—— 而那正好卡在 #65 四步顺序的第 ② 步上**

⚠⚠⚥⚠▣ **⚠ 隔离模拟必须【像真跑一样】** ——
⚠ **⚠ 第一版模拟把兄弟目录漏在 `sys.path` 之外 ⇒ ⇒ 报出 2 个【假缺口】**
⚠ **（⚠ `health.py` 的 `studio_config` ＋ `install-monitor.py` 的 `agent_support` 明明都在清单里）**
⚠ **⇒ ⇒ ⚠ 假红比不模拟更坏 ⇒ ⇒ **⇒ 模拟方法本身要有判据**

**只读**：只读仓内源码 ＋ 复制的副本（⚠ 副本落 `/tmp` · ⚠ 用完即删）。
**不写仓内任何文件、不发布、不改清单、不执行【部署态快照】里的任何脚本**（§5.122 纪律）。
⚠⚠⚥⚠▣ **⚠ 它不是探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍是 13**）
⚠ **⇒ ⇒ ⚠ 不加 `--fail-on-*` 面（⚠ ⇒ ⇒ **门禁面仍是 41**）⇒ ⇒ ⚠ CI 上的真闸是合同测试**

用法：
    python3 scripts/release_closure_audit.py
    python3 scripts/release_closure_audit.py --json
    python3 scripts/release_closure_audit.py --no-simulate
"""
from __future__ import annotations

import argparse
import ast
import io
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / 'tests'))

from _provenance import provenance  # noqa: E402  —— 读数出处的唯一真源
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源（⚠ 不许用 subprocess.run）

# ⚠⚠⚥⚠▣ **⚠ 三份登记都是【读】出来的，不许复制**（⚠ 复制的那份会腐）——
# ⚠ **① 清单** ＝ `RELEASE_FILES`（§5.123 的唯一真源）
# ⚠ **② 债台账** ＝ `DECLARED_DEBT`（§5.119 的逐处登记）
# ⚠ **③ 仓里的模块表** ＝ `_py_files` ＋ `NOT_OUR_CODE`（§5.115 的扫描口径）
from test_bounded_subprocess_contract import (  # noqa: E402
    _release_manifest_files,
    DECLARED_DEBT,
    NOT_OUR_CODE,
    _py_files,
)

#: ⚠ **隔离模拟的加载器**（⚠ **⚠ 必须像真跑一样**：⚠ 兄弟目录要进 `sys.path`）
#: ⚠ **⚠ `run_name='__not_main__'`** ⇒ ⇒ **不跑 `if __name__ == '__main__'`**（⚠ 无副作用）
#: ⚠ **⚠ `run_path` 会设 `__file__`** ⇒ ⇒ 那份脚本自己的 `sys.path.insert` 照常生效
LOADER = ("import sys,runpy;"
          "sys.path.insert(0, sys.argv[1]);"
          "runpy.run_path(sys.argv[2], run_name='__not_main__')")

#: ⚠ **单个模拟的默认超时（秒）**（⚠ 有界 ⇒ 挂住不许拖垮整轮）
DEFAULT_SIM_TIMEOUT = 60


# ══════════════════════════════════════════════════════════════
#  ① 三份登记（⚠ 全是读出来的）
# ══════════════════════════════════════════════════════════════

def manifest_files():
    """⇒ 发布清单（⚠ 从发布器读，⚠ 不许复制一份）。"""
    return tuple(_release_manifest_files())


def declared_debt():
    """⇒ 债台账（⚠ 逐处登记，⚠ 从合同测试读，⚠ 不许复制一份）。"""
    return dict(DECLARED_DEBT)


def module_index(root):
    """⇒ 仓内「模块名 → 相对路径列表」。

    ⚠⚠⚥ **⚠ 为什么扫全仓**：⚠ 一个清单里的文件可能 import 任何目录下的模块
    ⚠ **⇒ ⇒ 只扫 `scripts/` 会漏**（⚠ 而漏掉的那些就成了「假缺口」）
    """
    root = Path(root)
    index = {}
    for top in sorted(os.listdir(root)):
        if top.startswith('.') or not (root / top).is_dir():
            continue
        if top in NOT_OUR_CODE:
            continue
        for path in _py_files(str(root), top):
            name = Path(path).stem
            rel = os.path.relpath(path, str(root)).replace(os.sep, '/')
            index.setdefault(name, []).append(rel)
    return index


# ══════════════════════════════════════════════════════════════
#  ② 依赖闭包（⚠ AST，不执行）
# ══════════════════════════════════════════════════════════════

def local_imports(path, index):
    """⇒ 一个文件的一阶本地 import（⚠ 模块名集合）。

    ⚠⚠⚥ **⚠ 形状判据一律用 AST**（⚠ §5.65 的坑：注释里提一句不算）
    """
    try:
        with io.open(path, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_name = alias.name.split('.')[0]
                if root_name in index:
                    found.add(root_name)
        elif isinstance(node, ast.ImportFrom):
            if node.level:            # ⚠ 相对 import ⇒ 本目录内，不算缺口
                continue
            if not node.module:
                continue
            root_name = node.module.split('.')[0]
            if root_name in index:
                found.add(root_name)
    return found


def closure_gaps(root, files, index):
    """⇒ 清单的依赖闭包缺口（⚠ **逐个点名**：谁需要谁 · 仓内在哪 · 不在清单里）。

    ⚠⚠⚥ **⚠ 判据口径**：⚠ **「清单里有这个模块」就算闭包完整**
    ⚠ **⇒ ⇒ 不是「这个模块自己有没有依赖」**（⚠ 那要递归，⚠ 递归会牵扯
    ⚠ **「发布一个目录还是几个文件」这种尚未定的问题** ⇒ ⇒ 报【不可判】而不是猜）
    """
    root = Path(root)
    # ⚠⚠⚥ **⚠ 模块名 ↔ 清单里的【路径】不是一回事** ——
    # ⚠ **⚠ 清单里写的是 `ops/studio/studio_config.py`，⚠ 而 import 写的是 `studio_config`**
    # ⚠ **⇒ ⇒ 必须按【basename 去掉 .py】来比**（⚠ 否则 6 个假缺口 ⇒ ⇒ **假红比不判更坏**）
    file_modules = {Path(f).stem for f in files if f.endswith('.py')}
    gaps = []
    undetermined = []
    for rel in files:
        if not rel.endswith('.py'):
            continue
        path = root / rel
        if not path.is_file():
            undetermined.append({'file': rel, 'reason': '清单里的文件读不到'})
            continue
        deps = local_imports(str(path), index)
        if deps is None:
            undetermined.append({'file': rel, 'reason': '源码解析不了'})
            continue
        for dep in sorted(deps):
            if dep in file_modules:
                continue
            # ⚠ 仓内同名模块的候选路径（⚠ 可能不止一个 ⇒ ⇒ 全部点名，不猜）
            gaps.append({
                'importer': rel,
                'module': dep,
                'repo_paths': sorted(index.get(dep, [])),
                'in_manifest': False,
            })
    return gaps, undetermined


# ══════════════════════════════════════════════════════════════
#  ③ 清单 ∩ 债台账（⚠ 每次发布都会带出去的债）
# ══════════════════════════════════════════════════════════════

def debt_in_manifest(manifest, debt):
    """⇒ 清单里那些文件带着哪些登记在案的债（⚠ **逐处**：函数 ＋ 形状 ＋ 处数）。"""
    manifest_set = set(manifest)
    rows = []
    for (rel, func, shape), count in sorted(debt.items()):
        if rel not in manifest_set:
            continue
        rows.append({'file': rel, 'func': func, 'shape': shape, 'count': count})
    return rows


# ══════════════════════════════════════════════════════════════
#  ④ 隔离模拟（⚠ 发布物能不能被加载）
# ══════════════════════════════════════════════════════════════

def default_runner(cmd, cwd, timeout):
    """⇒ 真实通道（⚠ 有界 ⇒ 挂住不许拖垮整轮）。"""
    return _br.run_compat(cmd, cwd=cwd, capture_output=True, text=True,
                          timeout=timeout)


def simulate_publish(root, manifest, runner=None, timeout=DEFAULT_SIM_TIMEOUT):
    """⇒ 按清单建一个隔离副本，逐个加载（⚠ **用完即删**）。

    ⚠⚠⚥ **⚠ 三个纪律** ——
    ① **只跑仓内当前代码的副本**（⚠ **绝不执行【部署态快照】里的任何脚本** ⇒ §5.122 纪律）
    ② **加载器必须像真跑一样**（⚠ 兄弟目录进 `sys.path` ⇒ 否则报假缺口）
    ③ **不跑 `__main__`**（⚠ `run_name='__not_main__'` ⇒ 无副作用）
    """
    root = Path(root)
    runner = runner or default_runner
    workdir = tempfile.mkdtemp(prefix='wa-release-closure-')
    results = []
    try:
        # ⚠⚠⚥ **⚠ 复制阶段与加载阶段必须分开记**（⚠ 合成一处 ⇒ ⇒ 每个文件报两次）
        copied = {}
        for rel in manifest:
            src = root / rel
            if not src.is_file():
                copied[rel] = False
                continue
            dst = Path(workdir) / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(src), str(dst))
            copied[rel] = True
        for rel in manifest:
            # ⚠ **⚠ 只有 Python 才谈得上「能不能被加载」**
            # ⚠ **（⚠ `config/*.json` ＋ `docs/*.md` 不许混进来报「不可判」）**
            if not rel.endswith('.py'):
                continue
            dst = Path(workdir) / rel
            if not copied.get(rel) or not dst.is_file():
                results.append({'file': rel, 'state': 'UNDETERMINED',
                                'detail': '副本没落下来'})
                continue
            cmd = [sys.executable, '-B', '-c', LOADER, str(dst.parent), str(dst)]
            try:
                proc = runner(cmd, str(workdir), timeout)
            except Exception as exc:
                results.append({'file': rel, 'state': 'UNDETERMINED',
                                'detail': str(exc)[:200]})
                continue
            if proc.returncode == 0:
                results.append({'file': rel, 'state': 'LOADS', 'detail': None})
            else:
                detail = ((proc.stderr or '').strip().split('\n') or [''])[-1]
                results.append({'file': rel, 'state': 'FAILS',
                                'detail': detail[:200]})
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    return results, workdir


# ══════════════════════════════════════════════════════════════
#  ⑤ 审计
# ══════════════════════════════════════════════════════════════

def audit(root=ROOT, manifest=None, debt=None, index=None, runner=None,
          simulate=True, timeout=DEFAULT_SIM_TIMEOUT):
    """⇒ 审计读数（⚠ **纯只读**；⚠ 全部可注入 ⇒ 可测）。"""
    root = Path(root)
    manifest = tuple(manifest) if manifest is not None else manifest_files()
    debt = dict(debt) if debt is not None else declared_debt()
    index = index if index is not None else module_index(root)

    gaps, undetermined = closure_gaps(root, manifest, index)
    overlap = debt_in_manifest(manifest, debt)

    load_results = []
    if simulate:
        load_results, _workdir = simulate_publish(root, manifest,
                                                   runner=runner, timeout=timeout)

    failures = [r for r in load_results if r['state'] == 'FAILS']
    load_unknown = [r for r in load_results if r['state'] == 'UNDETERMINED']

    summary = {
        'manifest_files_total': len(manifest),
        'manifest_python_files': len([f for f in manifest if f.endswith('.py')]),
        'closure_gaps_total': len(gaps),
        'closure_undetermined_total': len(undetermined),
        'load_failures_total': len(failures),
        'load_undetermined_total': len(load_unknown),
        'debt_in_manifest_total': sum(r['count'] for r in overlap),
        'debt_in_manifest_files': sorted({r['file'] for r in overlap}),
        'published_release_self_consistent': (
            not gaps and not failures and not undetermined
            and not load_unknown) if simulate else None,
    }
    return {
        'provenance': provenance(),
        'audit': 'release_closure_audit',
        'root': str(root),
        'manifest': list(manifest),
        'closure_gaps': gaps,
        'closure_undetermined': undetermined,
        'load_results': load_results,
        'debt_in_manifest': overlap,
        'summary': summary,
    }


def render(data):
    lines = []
    s = data['summary']
    prov = data['provenance']
    lines.append('发布清单闭包 ⇄ 发布物可加载性 审计（§5.125）')
    lines.append('  测量时刻 %s ｜ 机器 %s' % (prov['measured_from'],
                                              prov['machine_node']))
    lines.append('  清单 %d 个文件（⚠ 其中 %d 个是 Python）' % (
        s['manifest_files_total'], s['manifest_python_files']))
    lines.append('')
    lines.append('【依赖闭包缺口】%d 处' % s['closure_gaps_total'])
    if not s['closure_gaps_total']:
        lines.append('  ✅ 清单里那些文件的本地依赖都在清单里')
    for gap in data['closure_gaps']:
        lines.append('  ⚠⚠⚥ %s 需要 %s' % (gap['importer'], gap['module']))
        lines.append('        仓内在：%s' % ', '.join(gap['repo_paths'] or '（找不到）'))
        lines.append('        ⚠ **不在发布清单里** ⇒ ⇒ 那份发布会 import 失败')
    if s['closure_undetermined_total']:
        lines.append('  ⚠ 不可判 %d 处：' % s['closure_undetermined_total'])
        for item in data['closure_undetermined']:
            lines.append('     · %s（%s）' % (item['file'], item['reason']))
    lines.append('')
    lines.append('【发布物可加载性】⚠ 失败 %d ｜ 不可判 %d' % (
        s['load_failures_total'], s['load_undetermined_total']))
    for row in data['load_results']:
        if row['state'] == 'FAILS':
            lines.append('  ⚠⚠⚥ %s' % row['file'])
            lines.append('        %s' % row['detail'])
        elif row['state'] == 'UNDETERMINED':
            lines.append('  ⚠ %s ⇒ 不可判（%s）' % (row['file'], row['detail']))
    if not data['load_results']:
        lines.append('  ⚠ 没跑隔离模拟（⚠ ⇒ 这一层不可判）')
    lines.append('')
    lines.append('【清单 ∩ 债台账】⚠ 每次发布都会带出去的债：%d 处' % (
        s['debt_in_manifest_total']))
    if not s['debt_in_manifest_total']:
        lines.append('  ✅ 清单里那些文件没有登记在案的债')
    for row in data['debt_in_manifest']:
        lines.append('  ⚠ %s :: %s :: %s（%d 处）' % (
            row['file'], row['func'], row['shape'], row['count']))
    lines.append('')
    lines.append('【结论】')
    lines.append('  ⚠ 发布物自洽吗：%s' % (
        '✅ 是' if s['published_release_self_consistent'] is True
        else ('⚠ **否**' if s['published_release_self_consistent'] is False
              else '⚠ 不可判（⚠ 没跑模拟）')))
    lines.append('  ⇒ ⇒ ⚠ **「发布器忠实搬了清单」≠「发布物能被加载」**')
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='发布清单闭包 ⇄ 发布物可加载性 审计（只读，§5.125）')
    parser.add_argument('--json', action='store_true', help='输出 JSON')
    parser.add_argument('--root', default=str(ROOT), help='仓根（可注入）')
    parser.add_argument('--no-simulate', action='store_true',
                        help='不跑隔离模拟（⚠ ⇒ 可加载性那一层不可判）')
    parser.add_argument('--timeout', type=int, default=DEFAULT_SIM_TIMEOUT,
                        help='单个加载的超时（秒）')
    args = parser.parse_args(argv)

    data = audit(root=args.root, simulate=not args.no_simulate,
                 timeout=args.timeout)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
