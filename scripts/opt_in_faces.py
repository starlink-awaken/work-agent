#!/usr/bin/env python3
"""⚠⚠⚥⚠▣ **§5.118：把 13 个探针的【所有 opt-in 面】逐个跑一遍** —— ⚠ **只读**。

⚠⚠⚥⚠▣⚠▣ **为什么要有这个脚本** ——
  ⚠ **日常巡检（`declaration_drift_sweep.py`）只跑 `--fail-on-declaration-drift`**
  ⇒ ⇒ ⚠ **⇒ 49 个面里的 48 个【从不被日常巡检调用】**
  ⇒ ⇒ ⚠⚠⚥ **⇒ 而其中有 23 个在两台机上至少一个红**（⚠ **实测 2026-10-27**）
  ⇒ ⇒ ⚠ **⇒ 「漂 0」这个绿灯的边界，从来没被写下来**

⚠⚠⚥⚠▣ **纪律** ——
  ⚠ **只读**：⚠ 每个面只追加一个 `--fail-on-*` 旗标（⚠ 不带任何写旗标）
  ⚠ **串行**：⚠ 并发会抬高机器负载 ⇒ ⇒ **假红**（⚠ 探针超时 ⇒ 退出码 4/5）
  ⚠ **有界**：⚠ 用共享实现 `scripts/_bounded_read.py`（⚠ 超时照抛，不无限等）
  ⚠ **不许当门禁**：⚠ 退出码非 0 的面**大多是已登记的待办**（⚠ #18 / #20 / #32 …）
    ⇒ ⇒ **本脚本只负责【把全景收上来】，判定归合同测试与文档**

⚠ **用法** ——
    python3 scripts/opt_in_faces.py                 # ⚠ 跑一遍（两机各自跑）
    python3 scripts/opt_in_faces.py --json          # ⚠ 机器可读
    python3 scripts/opt_in_faces.py --list-only     # ⚠ 只列面，不跑（⚠ 快）
    python3 scripts/opt_in_faces.py --json --out-dir ~/.local/state/work-agent/face-observations
                                                  # ⚠ §5.171：**落一份产物**（⚠ 仓外）
                                                  # ⚠ ⇒ ⇒ 「今天」从此是个输入 ⇒ ⇒
                                                  # ⚠ ⇒ ⇒ 那些要拿「今天」跟基线比的判据才有得比
"""
from __future__ import print_function

import argparse
import ast
import json
import os
import sys

ROOT = os.path.abspath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))

try:
    import _bounded_read as br
except ImportError:  # pragma: no cover - ⚠ 直接跑脚本时的兜底
    br = None

try:
    # ⚠⚠⚥ §5.143：**读数必须带出处** —— ⚠ 此前这份【机器段快照】只有主机名
    #   ⇒ ⇒ **基线拿不到 measured_from / machine_id** ⇒ ⇒ **只能写死 ⇒ ⇒ 那是不诚实的**
    from _provenance import provenance
except ImportError:  # pragma: no cover - ⚠ 直接跑脚本时的兜底
    provenance = None

try:
    # ⚠⚠⚥ §5.171：**留存策略的唯一真源**（⚠ 不许在这里另写一份剪枝逻辑）
    import _retention
except ImportError:  # pragma: no cover - ⚠ 直接跑脚本时的兜底
    _retention = None

DEFAULT_TIMEOUT = 75

#: ⚠⚠⚥⚠▣ **⚠ §5.171：观测产物的落点**（⚠ **仓外** ⇒ ⇒ 不进仓 ⇒ ⇒ 不触发「未复核报告入库」那条）
#: ⚠ **为什么必须落在仓外**：⚠ 那是一份**读数**，不是**声明** ⇒ ⇒ 声明才进仓（⚠ `docs/GATE-BASELINE.json`）
DEFAULT_OBS_DIR = os.path.join(os.path.expanduser('~'), '.local', 'state',
                               'work-agent', 'face-observations')

#: ⚠ **留存份数**（⚠ 与读数包同族 ⇒ ⇒ 14 份 ⇒ ⇒ ≈ 20 MB）
DEFAULT_KEEP = 14
# ⚠⚠⚥⚠▣ **少数面只在特定 mode 下才有意义** ⇒ ⇒ ⚠ **这些组合单独登记**
EXTRA_COMBOS = (
    ('model_gateway_probe.py', ('--mode', 'offline', '--fail-on-config-drift')),
    ('model_gateway_probe.py', ('--mode', 'offline', '--fail-on-declaration-drift')),
    ('model_gateway_probe.py', ('--mode', 'offline', '--fail-on-route-ambiguity')),
    ('model_gateway_probe.py', ('--mode', 'offline', '--fail-on-shared-key')),
    ('memory_layer_probe.py', ('--mode', 'all', '--fail-on-declaration-drift')),
    ('memory_layer_probe.py', ('--mode', 'all', '--fail-on-unit-exposure')),
    ('agent_cell_probe.py', ('--mode', 'all', '--fail-on-declaration-drift')),
    ('bot_dispatch_probe.py', ('--mode', 'fleet', '--fail-on-registry-drift')),
)


def probe_files(root=None):
    """⚠ **面清单从源码推导** —— ⚠ **不许手写一份清单**（⚠ 那会腐）。

    ⚠⚠⚥⚠▣ **⚠ `root` 可注入** ⇒ ⇒ ⚠ **判据才能在临时仓上被测**
    ⇒ ⇒ ⚠ **（⚠ 否则判据只能在自己的仓上跑 ⇒ ⇒ 测不了「新增一个面会怎样」）**
    """
    out = []
    scripts_dir = os.path.join(root or ROOT, 'scripts')
    for name in sorted(os.listdir(scripts_dir)):
        if name.endswith('_probe.py'):
            out.append(name)
    return out


def faces_of(path):
    """⚠ **从一个探针源码里抽出它的 `--fail-on-*` 面**。

    ⚠⚠⚥⚠▣ **⚠ 形状判据一律用 AST**（⚠ 仓库的老规矩）——
      ⚠ **按文本扫 ⇒ docstring 里提一句 `--fail-on-x` 也会被算进去**
      ⇒ ⇒ ⚠ **⇒ 判据自己会变红**（⚠ 这正是 §5.65 踩过的坑）
      ⇒ ⇒ ✅ **⇒ 只认 `add_argument('--fail-on-…')` 这个【定义点】**
    """
    flags = set()
    try:
        with open(path, encoding='utf-8') as _fh:
            tree = ast.parse(_fh.read())
    except (OSError, SyntaxError, ValueError):
        return []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = getattr(func, 'attr', None) or getattr(func, 'id', None)
        if name != 'add_argument':
            continue
        for arg in node.args:
            if (isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                    and arg.value.startswith('--fail-on-')
                    and len(arg.value) > len('--fail-on-')):
                flags.add(arg.value)
    return sorted(flags)


def called_flags(path, func_names=('run_bounded', 'run', 'run_compat',
                                   'check_output', 'check_call')):
    """⚠ **从【调用点】取真正被传出去的 `--fail-on-*`**。

    ⚠⚠⚥⚠▣ **⚠ 这是「巡检器到底调了哪些面」的唯一可信来源** ——
      ⚠ **按文本扫会撞上 docstring 里的一句提及**
      ⇒ ⇒ ⚠ **⇒ 那是假绿**（⚠ 判据说「巡检器跑了这个面」⇒ ⚠ 实际没跑）
      ⇒ ⇒ ✅ **⇒ 只认「传给这些函数的实参里的字符串字面量」**

    ⚠ **⚠ 只收【调用实参】里的字面量** ⇒ ⇒ ⚠ **docstring 不是实参 ⇒ 收不到**
    """
    found = set()
    try:
        with open(path, encoding='utf-8') as _fh:
            tree = ast.parse(_fh.read())
    except (OSError, SyntaxError, ValueError):
        return found
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = getattr(func, 'attr', None) or getattr(func, 'id', None)
        if name not in func_names:
            continue
        for sub in ast.walk(node):
            if (isinstance(sub, ast.Constant) and isinstance(sub.value, str)
                    and sub.value.startswith('--fail-on-')
                    and len(sub.value) > len('--fail-on-')):
                found.add(sub.value)
    return found


def _docstring_nodes(tree):
    """⚠⚥⚠▣ **把 docstring 的常量节点挑出来**（⚠ 它们不是「传出去的旗标」）。

    ⚠⚠⚥⚠▣ **⚠ 为什么必须排除** ——
      ⚠ **docstring 在 AST 里就是一个 `Expr(Constant(str))`**
      ⇒ ⇒ ⚠ **⇒ 不排除它 ⇒ docstring 里提一句旗标就会被算成「传了」**
      ⇒ ⇒ ⚠ **⇒ 那是最坏的假绿**（⚠ 判据说「巡检器跑了这个面」⇒ ⚠ 实际没跑）
    """
    out = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.FunctionDef,
                                 ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        body = getattr(node, 'body', None)
        if not body:
            continue
        first = body[0]
        if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)):
            out.add(id(first.value))
    return out


def wired_flags(path):
    """⚠⚥⚠▣ **宽口径：源码里【任何一个不是 docstring 的】旗标字面量**。

    ⚠⚠⚥⚠▣ **⚠ 为什么要有宽口径** ——
      ⚠ **紧口径（`called_flags`）只认「进程启动函数的实参」**
      ⇒ ⇒ ⚠ **⇒ 但巡检器也可能先 `argv.append('--fail-on-x')` 再传**
      ⇒ ⇒ ⚠ **⇒ 那种形态紧口径看不见 ⇒ ⇒ 判据会说「它没调这个面」**
      ⇒ ⇒ ⚠⚠⚥ **⇒ 那是假红方向**（⚠ 把「调了」说成「没调」）

    ⚠⚠⚥⚠▣ **⚠ 宽口径只用于【判「没被调用」】** —— ⚠ **宁可多报一个「可能被调用」**
      ⇒ ⇒ ⚠ **⇒ 也不要把「调了」说成「没调」**（⚠ **假绿优先堵**）

    ⚠ **⚠ 它仍然排除 docstring**（⚠ 见 `_docstring_nodes`）⇒ ⇒ ⚠ **docstring 提及不算**
    """
    found = set()
    try:
        with open(path, encoding='utf-8') as _fh:
            tree = ast.parse(_fh.read())
    except (OSError, SyntaxError, ValueError):
        return found
    doc_ids = _docstring_nodes(tree)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant):
            continue
        if id(node) in doc_ids:
            continue
        if (isinstance(node.value, str) and node.value.startswith('--fail-on-')
                and len(node.value) > len('--fail-on-')):
            found.add(node.value)
    return found


def all_faces(root=None):
    """⚠ **全仓的面**（⚠ 探针名 + 旗标；⚠ 外加 mode 组合）。

    ⚠⚠⚥⚠▣ **⚠ mode 组合只在【那个探针确实存在】时才算** ——
      ⚠ **否则临时仓里会凭空多出几个面** ⇒ ⇒ ⚠ **测试会被噪声绊倒**
    """
    out = []
    root = root or ROOT
    names = probe_files(root)
    for name in names:
        for flag in faces_of(os.path.join(root, 'scripts', name)):
            out.append((name, (flag,)))
    for name, extra in EXTRA_COMBOS:
        if name in names:
            out.append((name, extra))
    return out


def unique_faces(root=None):
    """⚠ **唯一的面** —— ⚠ **按【探针 × 旗标】唯一化**（⚠ `--mode` 变体不是新面）。

    ⚠⚠⚥⚠▣ **这是「面清单」的唯一实现** —— ⚠ **判据（§5.118）也调它**
    ⇒ ⇒ ⚠ **不许在别处再写一份扫源码的逻辑**（⚠ 那会腐）。
    """
    out = set()
    for name, args in all_faces(root):
        for flag in args:
            if flag.startswith('--fail-on-'):
                out.add((name[:-3], flag))
    return sorted(out)


def run_one(probe, args, timeout):
    """⚠ **跑一个面** —— ⚠ **退出码与报告都要留着**（⚠ §5.115：退出码只是门禁标志）。"""
    argv = [sys.executable, os.path.join('scripts', probe)] + list(args)
    if br is None:
        # ⚠⚠⚥⚠▣ **共享实现读不到 ⇒ 不许偷偷换一条【无界】的路**
        #   ⚠ **那条路就是 POSIX 陷阱**（⚠ `subprocess.run(timeout=)` 超时后无限等）
        #   ⚠⚠⚥ **⇒ 而「共享实现唯一一份字节」是仓库纪律** ⇒ ⇒ **不许在这里复制一份**
        #   ⇒ ⇒ ⚠ **⇒ 只能如实报「这一面跑不了」**
        return {'probe': probe, 'args': list(args), 'ran': False,
                'exit_code': None, 'status': 'NO_SHARED_IMPL',
                'stdout': '共享实现 scripts/_bounded_read.py 读不到 ⇒ 没法有界地跑'}
    res = br.run_bounded(argv, timeout=timeout, cwd=ROOT)
    stdout = res.get('stdout') or ''
    return {
        'probe': probe,
        'args': list(args),
        'ran': bool(res.get('ran')),
        'exit_code': res.get('returncode'),
        'status': res.get('status'),
        'stdout': stdout,
    }


def observation_stamp(payload):
    """⚠ **产物名里的那个时刻戳**（⚠ `2026-11-01T14:56:44Z` ⇒ ⇒ `20261101T145644Z`）。

    ⚠ **引出处那份唯一真源**（⚠ `_provenance.measured_from`）⇒ ⇒ 不许自己拼时间戳。
    """
    prov = (payload or {}).get('provenance') or {}
    return str(prov.get('measured_from') or 'unknown').replace(':', '').replace('-', '')


def write_observation(payload, out_dir=DEFAULT_OBS_DIR, keep=DEFAULT_KEEP):
    """⚠⚠⚥⚠▣ **⚠ §5.171：把这一轮观测【落成一份产物】** ⇒ ⇒ **「今天」从此是个输入**。

    ⚠⚠⚥ **⚠ 为什么这件事是本波的关键** ——
      ⚠ 此前 `opt_in_faces --json` 只把 JSON 打到 stdout ⇒ ⇒ **没有落盘**
      ⇒ ⇒ **⇒ 于是「今天」这个输入根本不存在**
      ⇒ ⇒ **⇒ 那些要拿「今天」跟基线比的判据（⚠ `gate_semantics_audit.machine_reading`）
      ⇒ ⇒ ⇒ ⇒ 永远拿不到输入 ⇒ ⇒ ⇒ ⇒ 日常入口里那条路从来没被走通过**
      ⇒ ⇒ **⇒ 而守恒面因此恒绿 ⇒ ⇒ ⇒ ⇒ 假绿**（⚠ 实测：⚠ 真值是「假账 5 + 漏登 3」）

    ⚠ **写的是【纯 JSON】**（⚠ stdout 上那份前面混了逐面进度行 ⇒ ⇒ 整份文件不是合法 JSON）
      ⇒ ⇒ **产物必须是能直接被 `json.load` 的那份**（⚠ `red_attribution_audit` 要的就是它）

    ⚠ **留存封顶**（⚠ 引 `_retention` 那份唯一真源 ⇒ ⇒ 不许另写一份剪枝逻辑）
      ⇒ ⇒ **剪了哪几个必须写出来**（⚠ 不许静默删）

    ⚠ **落点在仓外**（⚠ 那是一份读数、不是声明 ⇒ ⇒ 声明才进仓）

    ⚠ 返回 `{'path':…, 'name':…, 'retention': {…}}`；⚠ **写不了 ⇒ ⇒ 返回原因、不许假装写了**
    """
    if _retention is None:
        return {'path': None, 'name': None, 'retention': None,
                'reason': 'NO_SHARED_IMPL'}
    base = os.path.expanduser(out_dir)
    try:
        os.makedirs(base, exist_ok=True)
    except OSError as exc:
        return {'path': None, 'name': None, 'retention': None,
                'reason': 'OUT_DIR_UNWRITABLE: %s' % exc}
    stamp = observation_stamp(payload)
    name = 'faces-%s.json' % stamp
    path = os.path.join(base, name)
    body = json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True)
    try:
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(body)
        latest = os.path.join(base, 'latest.json')
        with open(latest, 'w', encoding='utf-8') as fh:
            fh.write(body)
    except OSError as exc:
        return {'path': None, 'name': None, 'retention': None,
                'reason': 'WRITE_FAILED: %s' % exc}
    pruned = _retention.prune_family(base, 'faces-*.json', keep, incoming_name=name)
    return {'path': path, 'name': name,
            'retention': _retention.retention_receipt(pruned, keep),
            'reason': 'OK'}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--list-only', action='store_true')
    ap.add_argument('--timeout', type=int, default=DEFAULT_TIMEOUT)
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--out-dir', default=None,
                    help='⚠ §5.171：观测产物落盘目录（⚠ 仓外）'
                         '（⚠ 不给 ⇒ ⇒ 不落盘 ⇒ ⇒ 「今天」这个输入就不存在）')
    ap.add_argument('--keep', type=int, default=DEFAULT_KEEP,
                    help='⚠ 观测产物留存份数（⚠ 默认 %d）' % DEFAULT_KEEP)
    ap.add_argument('--no-write', action='store_true',
                    help='⚠ 显式不许落盘（⚠ 形状判据认它 ⇒ ⇒ 合同测试不许写真机）')
    args = ap.parse_args(argv)

    faces = all_faces()
    if args.list_only:
        for probe, extra in faces:
            print('%-34s %s' % (probe, ' '.join(extra)))
        print('\n面总数 = %d' % len(faces))
        return 0

    results = []
    for probe, extra in faces:
        rec = run_one(probe, extra, args.timeout)
        results.append(rec)
        print('%-34s %-52s exit=%s ran=%s'
              % (probe, ' '.join(extra), rec['exit_code'], rec['ran']),
              flush=True)

    payload = {
        'machine': os.uname().nodename if hasattr(os, 'uname') else 'unknown',
        # ⚠ §5.143：**出处**（⚠ 测量时刻 ＋ 机器身份 ＋ 机器区分位）
        'provenance': (provenance() if provenance is not None else None),
        'face_count': len(results),
        'nonzero': [r for r in results if r['exit_code'] not in (0, None)],
        'results': results,
    }

    # ⚠⚠⚥⚠▣ **⚠ §5.171：落盘**（⚠ 只在【显式给了落点】且【没说不许写】时）
    written = None
    if args.no_write:
        written = {'path': None, 'name': None, 'retention': None,
                   'reason': '⚠ 显式不许写（`--no-write`）'}
    elif args.out_dir:
        written = write_observation(payload, args.out_dir, args.keep)
        payload['observation_artifact'] = written
    if written is not None:
        print('⚠ 观测产物：%s（%s）'
              % (written.get('name') or '（没写）', written.get('reason')))

    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=1))
    else:
        print('\n==== 非零退出码汇总（%d / %d）===='
              % (len(payload['nonzero']), len(results)))
        for rec in payload['nonzero']:
            print('  %-34s %-52s exit=%s'
                  % (rec['probe'], ' '.join(rec['args']), rec['exit_code']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
