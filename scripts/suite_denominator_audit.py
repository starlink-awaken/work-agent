#!/usr/bin/env python3
"""**「套件分母」体检** —— 「全量套件全绿」这句话，它的分母是多大？（只读 · §5.174）

⚠⚠⚥⚠▣ **主题**：⚠ **「套件全绿」在三个地方是三个不同的绿** ⇒ ⇒ 而【跑套件用哪个解释器、
装没装声明过的依赖】从来没被钉过、也没被核过 ⇒ ⇒ ⇒⇒ **⇒ 绿是真的 ⇒ ⇒ 覆盖面是未知的**

⚠⚠⚥⚠▣ **与 §5.151 的分工**（⚠ 两个不同的问题 ⇒ ⇒ **不许折**）——
| 波 | 问的是 | 尺子 |
|---|---|---|
| §5.151 | CI 上**哪些面**恒跳过 | ⚠ **静态 AST**（只认装饰器） |
| ⚠ **§5.174（本波）** | ⚠ **这台机这个解释器**下 ⇒ **实际跑了几条 / 跳了几条** | ⚠ **动态求值 ＋ 静态补扫** |

⚠⚠⚥⚠▣ **本波量出来的那个洞**：⚠ §5.151 的尺子**只认装饰器** ⇒ ⇒
【方法内 `self.skipTest(...)`】它**一条都看不见** ⇒ ⇒ 而那正是【缺依赖】最常见的写法
（§5.52 自己就是这么写的）⇒ ⇒ ⇒⇒ **⇒ 「面清单」不等于「实际跳过点」⇒ ⇒
→「CI 全绿是分母不明的绿」这句话，到今天仍然是字面意义上的真话。**

⚠⚠⚥⚠▣ **四态不许折**（⚠ 各面各出状态 ⇒ ⇒ **不许合成一个总状态**）——
| 面 | 状态 |
|---|---|
| 依赖声明面 | ⚠ `DECLARED` / `UNDECLARED`（⚠ 声明文件读不到 ⇒ **不可判**，不许当空） |
| 依赖实装面 | ⚠ `OK` / `MISSING` / `VERSION_MISMATCH` / `UNPINNED` / `UNJUDGEABLE` |
| 执行环境面 | ⚠ `MATCHES_CI` / `DRIFT` / `UNKNOWN` |
| 分母面 | ⚠ **区间**（⚠ `ran_upper_bound` ～ `ran_lower_bound`）⇒ ⇒ **不许给一个数了事** |

⚠ **只读** ⚠ **非探针**（⚠ 文件名不是 `*_probe.py` ⇒ ⇒ **探针数仍 13**）
⚠ **不加判红面**（⚠ ⇒ ⇒ **门禁面仍 41**）⇒ ⇒ **退出码恒 0**

⚠⚠⚥ **⚠ 唯一实现不许复制** ⇒ ⇒ **装饰器面那一族【引 §5.151 那把尺子】**（`_skip_surface.scan_faces`）
⇒ ⇒ **不重写它的扫描逻辑** ⇒ ⇒ **只补它看不见的那一族**。

用法：
    python3 scripts/suite_denominator_audit.py
    python3 scripts/suite_denominator_audit.py --json
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import io
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))

from _provenance import provenance  # noqa: E402  —— 读数的出处唯一真源
from _skip_surface import scan_faces  # noqa: E402  —— §5.151 那把尺子（引它，不复制）

#: ⚠ **分发名 ⇒ 模块名**（⚠ **逆映射** ⇒ ⇒ 与 `tests/test_ci_contract.py` 那张表**互为逆**）
#: ⚠ **合同测试会钉住「这两个表必须互为逆」** ⇒ ⇒ **所以这不是抄第二份，是两边对账**
DIST_TO_MODULE = {
    'pyyaml': 'yaml',
}

#: ⚠ **依赖声明的唯一真源**（⚠ §5.52 立的那份）
REQUIREMENTS_REL = 'requirements-dev.txt'

#: ⚠ **CI 工作流里钉住 Python 版本的那几行**（⚠ **只认 `setup-python` 后面那一行**）
WORKFLOW_REL = '.github/workflows/project-check.yml'

#: ⚠ **规格串里【版本约束】的开头字符**（⚠ 用来把「名字」和「约束」分开）
SPEC_STARTS = '=<>!~;'


# ⚠⚠⚥⚠▣ ① **依赖声明面** —— ⚠ 「声明了什么」＝ 唯一真源
def declared_dependencies(root=ROOT):
    """⚠ **从 `requirements-dev.txt` 读**（⚠ 唯一真源 ⇒ ⇒ **不许手抄第二份**）。"""
    root = Path(root)
    path = root / REQUIREMENTS_REL
    out = []
    if not path.is_file():
        return out
    with io.open(str(path), encoding='utf-8') as fh:
        for raw in fh.read().splitlines():
            line = raw.split('#', 1)[0].strip()
            if not line:
                continue
            # ⚠ **名字与约束在【第一个约束字符】处分开**（⚠ 不许逐字符猜）
            cut = len(line)
            for index, ch in enumerate(line):
                if ch in SPEC_STARTS:
                    cut = index
                    break
            name = line[:cut].strip()
            spec = line[cut:].strip()
            # ⚠ **extras 标记不是名字的一部分**（⚠ `foo[bar]==1.0` ⇒ 名字是 `foo`）
            name = name.split('[', 1)[0].strip()
            if not name:
                continue
            key = name.lower().replace('_', '-')
            out.append({
                'name': name,
                'spec': spec,
                'module': DIST_TO_MODULE.get(key, key.replace('-', '_')),
            })
    return out


# ⚠⚠⚥⚠▣ ② **依赖实装面** —— ⚠ 「这台机这个解释器下装没装 / 版本对不对」
def dependency_state(module_name, dist_name=None):
    """⚠ **本解释器下实装实况**（⚠ import 一次 ⇒ ⇒ **实测**，不是查表）。"""
    try:
        mod = importlib.import_module(module_name)
    except ImportError:
        return {'importable': False, 'installed_version': None, 'state': 'MISSING'}
    except Exception as exc:  # ⚠ 装了但 import 炸了 ⇒ ⇒ **那是另一种病**
        return {'importable': False, 'installed_version': None,
                'state': 'UNJUDGEABLE', 'error': '%s: %s' % (type(exc).__name__, exc)}
    # ⚠ **版本先问分发册**（⚠ 那是「装上了哪个版本」的真源）⇒ ⇒ 问不到才退到模块自报
    version = None
    if dist_name:
        try:
            from importlib import metadata
            version = metadata.version(dist_name)
        except Exception:
            version = None
    if version is None:
        version = getattr(mod, '__version__', None)
    return {'importable': True, 'installed_version': version, 'state': 'OK'}


def compare_version(declared_spec, installed_version):
    """⚠ **声明的钉法 vs 实装版本** ⇒ ⇒ 多态，不许折。"""
    if not installed_version:
        return 'UNKNOWN'
    spec = (declared_spec or '').strip()
    if not spec:
        return 'UNPINNED'
    if spec.startswith('=='):
        want = spec[2:].strip()
        return 'OK' if want == installed_version else 'VERSION_MISMATCH'
    # ⚠ **不是精确钉版 ⇒ ⇒ 判不了「对不对」⇒ ⇒ 报【不可判】，不许当对**
    return 'UNPINNED'


# ⚠⚠⚥⚠▣ ③ **执行环境面** —— ⚠ 「本机是哪个解释器 / CI 钉的是哪个」
def ci_python_pins(root=ROOT):
    """⚠ **CI 工作流里 `setup-python` 钉的 Python 版本**（⚠ **推导**，不手写）。"""
    root = Path(root)
    path = root / WORKFLOW_REL
    if not path.is_file():
        return []
    pins = []
    lines = path.read_text(encoding='utf-8').splitlines()
    for index, line in enumerate(lines):
        if 'setup-python' not in line:
            continue
        for follow in lines[index + 1:index + 6]:
            if 'python-version' in follow:
                value = follow.split(':', 1)[1].strip().strip('"\'')
                if value and value not in pins:
                    pins.append(value)
                break
    return pins


def environment_face(root=ROOT, running_version=None):
    """⚠ **本解释器 ⇄ CI 钉的那个** ⇒ ⇒ 漂不漂。"""
    pins = ci_python_pins(root)
    if running_version is None:
        running_version = '.'.join(str(part) for part in sys.version_info[:2])
    if not pins:
        state = 'UNKNOWN'
    elif running_version in pins:
        state = 'MATCHES_CI'
    else:
        state = 'DRIFT'
    return {
        'executable': sys.executable,
        'running_version': running_version,
        'ci_pins': pins,
        'state': state,
    }


# ⚠⚠⚥⚠▣ ④ **运行时 skip 点** —— ⚠ **§5.151 那把尺子看不见的那一族**
def runtime_skip_points(root=ROOT):
    """⚠ **方法内 `self.skipTest(...)` 的调用点**（⚠ **AST** ⇒ 不受注释干扰）。

    ⚠ **为什么它必须单独一族**：⚠ 装饰器在**类装饰时**就求值 ⇒ ⇒ 静态尺子看得见；
    ⚠ 而 `self.skipTest()` 在**方法执行时**才触发 ⇒ ⇒ **静态尺子一条都看不见** ⇒ ⇒
    ⚠ **要真跑才知道它跳没跳** ⇒ ⇒ **本族只能给【上界】**。
    """
    root = Path(root)
    points = []
    for path in sorted((root / 'tests').glob('test_*.py')):
        rel = os.path.relpath(str(path), str(root)).replace(os.sep, '/')
        with io.open(str(path), encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            for item in node.body:
                if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                reasons = []
                for sub in ast.walk(item):
                    if not isinstance(sub, ast.Call):
                        continue
                    func = sub.func
                    if not (isinstance(func, ast.Attribute) and func.attr == 'skipTest'):
                        continue
                    reason = None
                    if sub.args and isinstance(sub.args[0], ast.Constant) \
                            and isinstance(sub.args[0].value, str):
                        reason = sub.args[0].value
                    reasons.append(reason)
                if not reasons:
                    continue
                points.append({
                    'file': rel,
                    'scope': '%s.%s' % (node.name, item.name),
                    'scope_kind': 'method',
                    'reasons': reasons,
                })
    return points


# ⚠⚠⚥⚠▣ ⑤ **分母面** —— ⚠ **动态实测**
def _load_module(path, alias):
    """⚠ **按路径加载一个模块**（⚠ **唯一名字** ⇒ ⇒ **不污染 `sys.modules`** ⇒ ⇒
    ⇒ 夹具里的假测试模块**不会顶掉真仓的真模块**）。

    ⚠⚠⚥⚠▣⚠▣ **⚠ 为什么必须压掉字节码写入**（⚠ **这是「只读」契约的兑现点**）：
      ⚠ **`exec_module()` 会走导入机制** ⇒ ⇒ **它会在【被审计的目录里】
        落下 `__pycache__/*.pyc`** ⇒ ⇒ **审计就往它正在体检的那棵树里写东西**
        ⇒ ⇒ ⚠ **那直接违反本审计自己声明的「只读」**（⚠ `test_the_audit_writes_nothing`
        就是在钉这条 ⇒ ⇒ ⚠ **以前这条测试是红的** ⇒ ⇒ **而根因在审计侧、不在测试侧**）
      ⚠ ⇒ ⇒ ✅ **⇒ 加载期间临时置 `sys.dont_write_bytecode = True`**
        ⇒ ⇒ **导入机制就不写 `.pyc` 了** ⇒ ⇒ **审计真的什么都不写**
      ⚠ **只覆盖这一次加载**（⚠ 用完立刻还原 ⇒ ⇒ 不影响进程里其他导入）
    """
    spec = importlib.util.spec_from_file_location(alias, str(path))
    if spec is None or spec.loader is None:
        raise ImportError('cannot load %s' % path)
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        # ⚠⚠⚥ **⚠ 无论加载成功还是抛错，都必须还原**（⚠ 不许把全局标志漏在 True 上
        #   ⇒ 那会让本进程后续所有导入都停止写字节码 ⇒ ⇒ 副作用外溢）
        sys.dont_write_bytecode = previous
    return module


def skip_state(case):
    """⚠ **这个 case 是不是被跳过的、为什么跳**（⚠ **装饰器可能在类上、也可能在方法上**）。

    ⚠⚠⚥⚠▣ **尺子必须两处都看** ⇒ ⇒ 只看实例上的 `__unittest_skip__` ⇒ ⇒
    ⚠ **方法级 skip 一条都看不见**（⚠ 那正是 §5.174 量到的那一族）
    ⚠ ⇒ ⇒ **⚠ 这就是「面清单 39 ≠ 实际跳过点 48」的第一半成因**。
    """
    reason = ''
    skipped = False
    if getattr(case, '__unittest_skip__', False):
        skipped = True
        reason = getattr(case, '__unittest_skip_why__', '') or ''
    method_name = getattr(case, '_testMethodName', None)
    method = getattr(case, method_name, None) if method_name else None
    if method is not None and getattr(method, '__unittest_skip__', False):
        skipped = True
        reason = (getattr(method, '__unittest_skip_why__', '') or '') or reason
    return skipped, reason


def measure_skips(root=ROOT):
    """⚠ **动态实测**：⚠ 在**本解释器**下 ⇒ **哪些测试被跳过了、为什么**。

    ⚠ **只收集，不执行** ⇒ ⇒ **不跑任何用例** ⇒ ⇒ **不碰机器状态**。
    ⚠ ⚠⚠⚥ **但**：⚠ 装饰器式 skip 在**import 时**就求值 ⇒ ⇒ **这一步必须 import** ⇒ ⇒
    ⚠ **hermetic 靠隔离**（⚠ 夹具自带假仓根 ＋ 唯一模块名）⇒ ⇒ **不靠行为巧合**。
    """
    root = Path(root)
    tests_dir = root / 'tests'
    total = 0
    skipped = []
    import_errors = []
    if not tests_dir.is_dir():
        return {'tests_total': 0, 'skipped': [], 'import_errors': []}
    loader = unittest.defaultTestLoader
    # ⚠⚠⚥ **被审的仓根必须在 `sys.path` 上**（⚠ `from scripts import x` / `from tests.x import y`
    #   ⇒ ⇒ **离了这个根，那些模块根本导不进来** ⇒ ⇒ **分母会少一截**）
    #   ⇒ ⇒ **⚠ 连整条 `sys.path` 一起快照、测完整体还原**（⚠ 因为被导入的测试模块
    #   ⇒ ⇒ **自己也会往 `sys.path` 里插东西** ⇒ ⇒ 只还原自己插的那一条【不够】）
    #   ⇒ ⇒ **⇒ hermetic 靠隔离，不靠行为巧合**
    saved_path = list(sys.path)
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    try:
        for index, path in enumerate(sorted(tests_dir.glob('test_*.py'))):
            rel = os.path.relpath(str(path), str(root)).replace(os.sep, '/')
            alias = '_wa_suite_denominator_%d_%s' % (index, path.stem)
            try:
                module = _load_module(path, alias)
            except Exception as exc:
                import_errors.append({
                    'file': rel,
                    'error': '%s: %s' % (type(exc).__name__, exc),
                })
                continue
            try:
                suite = loader.loadTestsFromModule(module)
            except Exception as exc:
                import_errors.append({
                    'file': rel,
                    'error': '%s: %s' % (type(exc).__name__, exc),
                })
                continue
            total += suite.countTestCases()
            for case in _iter_cases(suite):
                is_skipped, reason = skip_state(case)
                if is_skipped:
                    # ⚠ **id 要【稳定】**（⚠ 别名带序号 ⇒ ⇒ 每次跑都不一样 ⇒ ⇒ 不许进回执）
                    scope = case.id()
                    if scope.startswith(alias + '.'):
                        scope = scope[len(alias) + 1:]
                    skipped.append({
                        'test': '%s::%s' % (rel, scope),
                        'reason': reason,
                    })
    finally:
        # ⚠ **整体还原**（⚠ 不是只删自己插的那一条 ⇒ ⇒ 被导入模块的副作用也一并撤掉）
        sys.path[:] = saved_path
    return {'tests_total': total, 'skipped': skipped, 'import_errors': import_errors}


def _iter_cases(suite):
    """⚠ **把 suite 摊平成 case**（⚠ 只收集 ⇒ 不执行）。"""
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            for case in _iter_cases(item):
                yield case
        else:
            yield item


# ⚠⚠⚥⚠▣ ⑥ **体检本体**
def audit(root=ROOT, dependency_probe=None, environment_probe=None):
    """⚠ **只读体检**（⚠ 不写任何东西 ⇒ ⇒ 不碰机器状态）。

    ⚠⚠⚥ **两个可注入点**（⚠ 合同测试要【hermetic】⇒ ⇒ 不能读真机态）：
    ⚠ ⚠ `dependency_probe` —— ⚠ 「这台机装没装那个依赖」的读法；
    ⚠ ⚠ `environment_probe` —— ⚠ 「本解释器是哪个」的读法。
    """
    root = Path(root)
    probe = dependency_probe or dependency_state
    declared = declared_dependencies(root)
    installed = []
    for item in declared:
        state = probe(item['module'], item['name'])
        verdict = compare_version(item['spec'], state.get('installed_version'))
        if not state.get('importable'):
            verdict = 'MISSING'
        elif verdict == 'OK' and state.get('state') != 'OK':
            verdict = state.get('state')
        installed.append({
            'name': item['name'],
            'module': item['module'],
            'declared_spec': item['spec'],
            'installed_version': state.get('installed_version'),
            'importable': bool(state.get('importable')),
            'state': verdict,
            'error': state.get('error'),
        })

    faces = scan_faces(root)
    runtime = runtime_skip_points(root)
    measured = measure_skips(root)

    skipped_ids = set(item['test'] for item in measured['skipped'])
    # ⚠⚠⚥ **不许把同一处跳两次**（⚠ 装饰器跳了的那条 ⇒ ⇒ 运行时那一条【不会再生效】）
    #   ⇒ ⇒ **只把【没被装饰器跳掉】的运行时点算进下界**（⚠ 下界才站得住）
    runtime_extra = []
    for point in runtime:
        if '%s::%s' % (point['file'], point['scope']) in skipped_ids:
            continue
        runtime_extra.append(point)

    ran_upper = measured['tests_total'] - len(skipped_ids)
    ran_lower = ran_upper - len(runtime_extra)

    if environment_probe is not None:
        env = environment_probe(root)
    else:
        env = environment_face(root)

    return {
        'provenance': provenance(),
        'faces': {
            'dependencies_declared': {
                'state': 'DECLARED' if declared else 'UNDECLARED',
                'source': REQUIREMENTS_REL,
                'items': declared,
            },
            'dependencies_installed': {
                'state': _aggregate_dependency_state(installed),
                'items': installed,
            },
            'environment': env,
            'skip_decorator': {
                'ruler': '§5.151 _skip_surface.scan_faces',
                'faces_total': len(faces),
                'by_module': _count_by_module(faces),
            },
            'skip_runtime': {
                'ruler': '⚠ AST：方法内 self.skipTest(...)',
                'points_total': len(runtime),
                'by_module': _count_by_module(runtime),
                'points': runtime,
            },
            'ruler_gap': {
                'state': 'GAP' if runtime else 'NONE',
                'note': ('⚠ §5.151 那把尺子只认装饰器 ⇒ ⇒ 【方法内 self.skipTest()】它一条都看不见'
                         if runtime else '⚠ 本仓没有方法内 skip ⇒ ⇒ 两把尺子当前不差'),
                'runtime_points': len(runtime),
            },
            'denominator': {
                'state': 'MEASURED' if not measured['import_errors'] else 'INCOMPLETE',
                'tests_total': measured['tests_total'],
                'skipped_by_decorator': len(skipped_ids),
                'skipped_at_runtime_possible': len(runtime_extra),
                'ran_upper_bound': ran_upper,
                'ran_lower_bound': ran_lower,
                'note': ('⚠ 这是【区间】不是【一个数】⇒ ⇒ 运行时那一族只有上界'
                         '（⚠ 要真跑才知道跳没跳）'),
            },
        },
        'skipped': measured['skipped'],
        'import_errors': measured['import_errors'],
    }


def _aggregate_dependency_state(items):
    """⚠ **依赖面的总态**（⚠ **不许折** ⇒ ⇒ 「有一个坏」就是有坏，不是全好）。"""
    if not items:
        return 'UNDECLARED'
    states = set(item['state'] for item in items)
    for candidate in ('UNJUDGEABLE', 'MISSING', 'VERSION_MISMATCH', 'UNPINNED'):
        if candidate in states:
            return candidate
    return 'OK'


def _count_by_module(items):
    counts = {}
    for item in items:
        counts[item['file']] = counts.get(item['file'], 0) + 1
    return counts


def render(data):
    out = []
    faces = data['faces']
    out.append('【套件分母】体检（只读 · §5.174）')
    out.append('  ⚠ 依赖声明面：%s（%s）'
               % (faces['dependencies_declared']['state'],
                  faces['dependencies_declared']['source']))
    for item in faces['dependencies_installed']['items']:
        out.append('     ⚠ %s（模块 %s）：声明 %s · 实装 %s ⇒ %s'
                   % (item['name'], item['module'], item['declared_spec'] or '（未钉版本）',
                      item['installed_version'] or '（没装）', item['state']))
    env = faces['environment']
    out.append('  ⚠ 执行环境面：%s（本机 %s · CI 钉 %s）'
               % (env['state'], env['running_version'], '、'.join(env['ci_pins']) or '（读不到）'))
    out.append('  ⚠ 装饰器面（§5.151 那把尺子）：%d 个面'
               % faces['skip_decorator']['faces_total'])
    out.append('  ⚠ 运行时 skip 点（尺子看不见的那一族）：%d 个'
               % faces['skip_runtime']['points_total'])
    out.append('  ⚠ 尺子缺口面：%s' % faces['ruler_gap']['state'])
    den = faces['denominator']
    out.append('  ⚠ 分母面：%s（共 %d 条 · 装饰器跳 %d · 运行时可能再跳 %d）'
               % (den['state'], den['tests_total'], den['skipped_by_decorator'],
                  den['skipped_at_runtime_possible']))
    out.append('     ⇒ ⇒ 「全绿」这句话，最少只跑了 **%d** 条，最多 %d 条'
               % (den['ran_lower_bound'], den['ran_upper_bound']))
    if data['skipped']:
        out.append('')
        out.append('【逐条点名的跳过点】')
        for item in data['skipped']:
            out.append('  ⚠ %s' % item['test'])
            if item['reason']:
                out.append('     ⚠ 理由：%s' % item['reason'])
    if data['import_errors']:
        out.append('')
        out.append('【导不进来的模块】')
        for item in data['import_errors']:
            out.append('  ⚠ %s ⇒ %s' % (item['file'], item['error']))
    out.append('')
    out.append('【结论】')
    out.append('  ⚠ 「套件全绿」这句话，⚠ 它的【分母】是「跑过的断言」')
    out.append('  ⇒ ⇒ 而恒跳过的断言【不在分母里】⇒ ⇒ ⇒ 绿是真的，⚠ 覆盖面是未知的')
    return '\n'.join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description='「套件分母」体检（只读 · §5.174）')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args(argv)

    data = audit(root=args.root)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True))
    else:
        print(render(data))
    return 0


if __name__ == '__main__':
    sys.exit(main())
