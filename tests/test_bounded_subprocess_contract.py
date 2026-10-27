"""§5.115 的合同测试：**子进程不许用 POSIX 陷阱形状**。

⚠⚠⚥⚠▣⚠▣ **这一层守的是本波最贵的那条纪律** ——

  ⚠ **`subprocess.run(..., timeout=)` 在 POSIX 上是【陷阱】**：
  ⚠ 超时后它调 `process.wait()`（**无限等**）⇒ ⇒ **父进程跟着一起挂死**
  ⚠ ⇒ ⇒ ⚠ **实测（2026-10-27 · MBP）：巡检器挂了 17 分钟没返回**
  ⚠ ⇒ ⇒ ⚠ **那一轮的读数【全丢】**（⚠ 而那恰好是「挂载又挂了」的时候）

⚠⚠⚥ **⚠ 同一个坑还有第二种写法** ——
  ⚠ **`Popen(...).communicate(timeout=)`**（⚠ CPython 内部同样是 `kill()` ⇒ `wait()`）
  ⇒ ⇒ ⚠ **判据必须两个都管**

⚠⚠⚥ **⚠ 为什么用 AST 而不是文本** ——
  ⚠ **注释里写一句「为什么不用它」就会把自己弄红** ⇒ ⇒ ⚠ **文本判据 = 假红**
  ⚠ （⚠ §5.114 已经踩过：⚠ 注释里解释「为什么不用 `subprocess.run(timeout=)`」⇒ 自己变红）

⚠⚠⚥ **⚠ 允许自己管超时的只有一种地方** ——
  ⚠ **函数名以 `_bounded` 结尾的实现点**（⚠ `run_bounded` / `_run_bounded`）
  ⇒ ⇒ ⚠ **这是【两份实现】（⚠ 共享实现 ＋ 远端脚本那份）⇒ 判据两个都钉住**
"""
from __future__ import annotations

import ast
import io
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ⚠⚠⚥ **⚠ 扫描范围**：⚠ **本仓维护的代码**
#   ⚠ `scripts/`（⚠ 探针层 ＋ 巡检器 ＋ 运维引擎 ＋ 一次性脚本）
#   ⚠ `tests/`（⚠ 测试自己起的子进程 ⇒ 挂住 = CI 挂住 = 假绿来源）
SCAN_DIRS = ('scripts', 'tests')

# ⚠⚠⚥ **⚠ 不是本仓的代码**（⚠ **完全不计债** —— ⚠ 改它 = 篡改历史材料）
NOT_OUR_CODE = {
    'materials': '外部材料快照（⚠ 改它 = 篡改历史材料）',
    'reports': '产物快照（⚠ 同上）',
}

# ⚠⚠⚥ **⚠ 本仓的代码、但本波不迁**（⚠ **计债** —— ⚠ 新增一个就炸）
DEFERRED_SCOPE = {
    'ops': '工作站工具链 ＋ 舰队发布候选（⚠ 发布产物要下发到节点 ⇒ 改它要走发布链）',
    'services': '独立服务（⚠ 零第三方依赖 ＋ 自带 .service ⇒ 跨树依赖会打断部署）',
}

# ⚠⚠⚥ **⚠ 范围外的「已知债」**（⚠ 逐个文件列出来 ⇒ 新增文件会立刻炸）
DECLARED_DEBT = {
    'ops/native-fleet/n4-c2/files/scripts/fleet_native.py',
    'ops/studio/benchmark-native-route.py',
    'ops/studio/health.py',
    'services/lb-worker/app.py',
}

SKIP_DIRS = {'__pycache__', '.git', 'node_modules', '.venv', '.tox'}


def _py_files(root, top):
    """⚠ **列出 `top` 下的所有 `.py`**（⚠ 跳过点目录 ＋ 缓存目录）。"""
    out = []
    base = os.path.join(root, top)
    if not os.path.isdir(base):
        return out
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [d for d in dirnames
                       if d not in SKIP_DIRS and not d.startswith('.')]
        for fn in sorted(filenames):
            if fn.endswith('.py'):
                out.append(os.path.join(dirpath, fn))
    return out


def _rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, '/')


def _is_subprocess_attr(node, attr):
    """⚠ `node` 是不是 `subprocess.<attr>`。"""
    return (isinstance(node, ast.Attribute) and node.attr == attr
            and isinstance(node.value, ast.Name)
            and node.value.id == 'subprocess')


def _popen_names(func):
    """⚠ **找出这个函数里「哪些名字是 `subprocess.Popen` 的产物」**。

    ⚠⚠⚥ **⚠ 为什么必须认「分裂写法」** ——
      ⚠ **陷阱形状有两种写法**：
      ⚠ ① `subprocess.Popen(...).communicate(timeout=...)`（⚠ 内联）
      ⚠ ② `p = subprocess.Popen(...)` ⇒ `p.communicate(timeout=...)`（⚠ 分裂）
      ⚠ ⇒ ⇒ ⚠ **只认 ① 的话 ⇒ ② 能溜过去**（⚠ 实测：⚠ 第一版判据就被溜过去了）
    """
    names = set()
    for node in ast.walk(func):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call) \
                and isinstance(node.value.func, ast.Attribute) \
                and node.value.func.attr == 'Popen' \
                and isinstance(node.value.func.value, ast.Name) \
                and node.value.func.value.id == 'subprocess':
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    names.add(tgt.id)
    return names


def _communicate_timeout_call(node, popen_names):
    """⚠ **这个 `.communicate(timeout=)` 是在跟 `Popen` 的产物说话吗**。"""
    if not (isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'communicate'):
        return False
    if not any(k.arg == 'timeout' for k in node.keywords):
        return False
    recv = node.func.value
    inline = (isinstance(recv, ast.Call)
              and isinstance(recv.func, ast.Attribute)
              and recv.func.attr == 'Popen'
              and isinstance(recv.func.value, ast.Name)
              and recv.func.value.id == 'subprocess')
    named = isinstance(recv, ast.Name) and recv.id in popen_names
    return bool(inline or named)


def _run_call_sites(path):
    """⚠ **AST 找出 `subprocess.run` / `check_output` / `check_call`**。

    ⚠ **带 `timeout=`** ⇒ ⚠ **POSIX 陷阱**（⚠ 超时后 `process.wait()` 无限等）
    ⚠ **不带 `timeout=`** ⇒ ⚠ **无界等待**（⚠ 子进程不退出 ⇒ 父进程永不返回）
    ⇒ ⇒ ⚠ **两者都是「父进程被子进程挂死」** ⇒ ⇒ ⚠ **同一个治法**
    """
    with io.open(path, encoding='utf-8') as fh:
        src = fh.read()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return [(0, 'syntax_error')]
    hits = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        fn = node.func
        if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) \
                and fn.value.id == 'subprocess' \
                and fn.attr in ('run', 'check_output', 'check_call'):
            has_timeout = any(k.arg == 'timeout' for k in node.keywords)
            hits.append((node.lineno,
                         'subprocess.%s(%s)' % (fn.attr,
                                                'timeout=' if has_timeout
                                                else 'no-timeout')))
    return hits


def _communicate_timeout_sites(path):
    """⚠ **AST 找出所有「`Popen` 的产物 + `.communicate(timeout=)`」**。"""
    with io.open(path, encoding='utf-8') as fh:
        src = fh.read()
    tree = ast.parse(src)
    hits = []
    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        popen_names = _popen_names(func)
        for node in ast.walk(func):
            if _communicate_timeout_call(node, popen_names):
                hits.append((node.lineno, 'Popen().communicate(timeout=)'))
    return hits


def _trap_sites(path, only_posix=False):
    """⚠ **AST 找出这个文件里的「陷阱形状」**（⚠ 范围外计债用）。

    :param only_posix: ⚠ **只要 POSIX 陷阱**（⚠ `timeout=` 那两种）
      ⇒ ⇒ ⚠ **「无界等待」不算**（⚠ 操作脚本里那些是【有意跑完】的）
    """
    hits = []
    for lineno, what in _run_call_sites(path):
        if only_posix and 'timeout=' not in what:
            continue
        hits.append((lineno, what))
    hits.extend(_communicate_timeout_sites(path))
    return hits


def _communicate_timeout_outside_bounded(path):
    """⚠ **「自己管超时」只许发生在 `*_bounded` 的函数里**。

    ⚠⚠⚥ **⚠ 这就是「两份实现」的判据** ——
      ⚠ **共享实现 `run_bounded`** ＋ ⚠ **远端脚本那份 `_run_bounded`**
      ⇒ ⇒ ⚠ **两处都许** ⇒ ⇒ ⚠ **别处一律不许**

    ⚠⚠⚥ **⚠ 两种写法都要认**（⚠ 内联 ＋ 分裂）—— ⚠ 第一版只认内联 ⇒ **被溜过去**
    """
    with io.open(path, encoding='utf-8') as fh:
        src = fh.read()
    tree = ast.parse(src)
    bad = []
    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if func.name.endswith('_bounded'):
            continue
        popen_names = _popen_names(func)
        for node in ast.walk(func):
            if _communicate_timeout_call(node, popen_names):
                bad.append((node.lineno, func.name))
    return bad


class TestBoundedSubprocessShape(unittest.TestCase):
    """⚠⚠⚥⚠▣ **§5.115：仓内不许再出现 POSIX 陷阱形状**。"""

    def test_no_subprocess_run_in_scanned_scope(self):
        """⚠⚠⚥⚠▣ **`subprocess.run` / `check_output` / `check_call` 一律不许**。

        ⚠ **带 `timeout=`** ⇒ ⚠ **POSIX 陷阱**（⚠ 超时后 `process.wait()` 无限等）
        ⚠ **不带 `timeout=`** ⇒ ⚠ **无界等待**（⚠ 子进程不退出 ⇒ 父进程永不返回）
        ⇒ ⇒ ⚠ **两者都是「父进程被子进程挂死」** ⇒ ⇒ ⚠ **同一个治法**
        ⇒ ⇒ ✅ **⇒ 唯一许用的形状是 `_br.run_compat(...)`**
        """
        bad = []
        for top in SCAN_DIRS:
            for path in _py_files(ROOT, top):
                for lineno, what in _run_call_sites(path):
                    bad.append('%s:%d %s' % (_rel(path), lineno, what))
        self.assertEqual(
            bad, [],
            '⚠⚠⚥⚠▣ **POSIX 陷阱形状不许再出现**（⚠ 用 `_br.run_compat(...)`）：\n  '
            + '\n  '.join(bad))

    def test_popen_communicate_timeout_only_in_bounded_impls(self):
        """⚠⚠⚥⚠▣ **`Popen().communicate(timeout=)` 只许在 `*_bounded` 的函数里**。

        ⚠⚠⚥ **⚠ 这是【两份实现】的判据** ——
          ⚠ 共享实现 `run_bounded`（⚠ `scripts/_bounded_read.py`）
          ⚠ ＋ 远端脚本那份 `_run_bounded`（⚠ `scripts/model_gateway_probe.py`）
        ⇒ ⇒ ⚠ **两处都许** ⇒ ⇒ ⚠ **别处一律不许**
        """
        bad = []
        for top in SCAN_DIRS:
            for path in _py_files(ROOT, top):
                for lineno, func in _communicate_timeout_outside_bounded(path):
                    bad.append('%s:%d （在 `%s` 里）' % (_rel(path), lineno, func))
        self.assertEqual(
            bad, [],
            '⚠⚠⚥⚠▣ **只有 `*_bounded` 的函数才许自己管超时**：\n  '
            + '\n  '.join(bad))

    def test_the_two_bounded_implementations_exist(self):
        """⚠⚠⚥ **两份实现必须都还在**（⚠ 判据不许钉住一个不存在的东西）。"""
        br = os.path.join(ROOT, 'scripts', '_bounded_read.py')
        self.assertTrue(os.path.isfile(br), '⚠ 共享实现不见了')
        with io.open(br, encoding='utf-8') as fh:
            src = fh.read()
        self.assertIn('def run_bounded(', src)
        self.assertIn('def run_compat(', src)
        mg = os.path.join(ROOT, 'scripts', 'model_gateway_probe.py')
        with io.open(mg, encoding='utf-8') as fh:
            self.assertIn('def _run_bounded(', fh.read())

    def test_the_sanctioned_path_is_the_one_probes_use(self):
        """⚠⚠⚥⚠▣ **探针必须走共享实现**（⚠ 不许自己 `import subprocess` 就完事）。"""
        for name in ('model_gateway_probe.py', 'memory_layer_probe.py',
                     'card_records_probe.py', 'curation_candidates_probe.py',
                     'declaration_drift_sweep.py'):
            path = os.path.join(ROOT, 'scripts', name)
            self.assertTrue(os.path.isfile(path), name)
            with io.open(path, encoding='utf-8') as fh:
                src = fh.read()
            self.assertIn('import _bounded_read as _br', src,
                          '⚠ %s 必须走共享实现' % name)


class TestRunCompatSemantics(unittest.TestCase):
    """⚠⚠⚥ **§5.115：`run_compat` 必须与 `subprocess.run` 【语义等价】**。

    ⚠⚠⚥ **⚠ 换了形状不许换语义** ——
      ⚠ **超时 ⇒ 照抛 `TimeoutExpired`**（⚠ 有 4 处靠它 catch）
      ⚠ **进程起不来 ⇒ 照抛 `OSError`**（⚠ `fleet_observe` 靠它分流两种故障）
      ⚠ **`check=True` ＋ 非 0 ⇒ 照抛 `CalledProcessError`**
      ⚠ **不给 `text` ⇒ 给的是 bytes**（⚠ 默认不许改成 str）
    """

    def setUp(self):
        import sys
        self.sys = sys
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import _bounded_read
        self.br = _bounded_read

    def test_timeout_raises_timeout_expired(self):
        """⚠⚠⚥ **超时 ⇒ 照抛 `TimeoutExpired`**（⚠ 不许改成「返回 None」）。"""
        import subprocess
        with self.assertRaises(subprocess.TimeoutExpired):
            self.br.run_compat(
                [self.sys.executable, '-c', 'import time; time.sleep(30)'],
                timeout=1)

    def test_process_that_cannot_start_raises_oserror(self):
        """⚠⚠⚥ **进程压根没起来 ⇒ 照抛 `OSError`**（⚠ 不是 `TimeoutExpired`）。"""
        with self.assertRaises(OSError):
            self.br.run_compat(['/nonexistent/definitely-not-here'], timeout=5)

    def test_check_true_raises_called_process_error(self):
        """⚠⚠⚥ **`check=True` ＋ 非 0 ⇒ 照抛 `CalledProcessError`**。"""
        import subprocess
        with self.assertRaises(subprocess.CalledProcessError):
            self.br.run_compat(
                [self.sys.executable, '-c', 'raise SystemExit(3)'],
                check=True, timeout=10)

    def test_non_text_gives_bytes(self):
        """⚠⚠⚥ **不给 `text` ⇒ 给的是 bytes**（⚠ 默认不许改成 str）。"""
        proc = self.br.run_compat(
            [self.sys.executable, '-c', 'print(1)'], timeout=10)
        self.assertIsInstance(proc.stdout, bytes)

    def test_text_gives_str(self):
        """⚠⚠⚥ **`text=True` ⇒ 给的是 str**。"""
        proc = self.br.run_compat(
            [self.sys.executable, '-c', 'print(1)'], text=True, timeout=10)
        self.assertIsInstance(proc.stdout, str)

    def test_ran_tells_it_actually_executed(self):
        """⚠⚠⚥⚠▣ **`ran` 才分得清「跑完了但退出码非 0」与「压根没起来」**。

        ⚠ **这是 §5.115 的根** ——
          ⚠ **`status` 把两者混成 `FAILED`** ⇒ ⇒ ⚠ **巡检器在解析 JSON 之前就 return**
          ⇒ ⇒ ⚠ **报告从来没被看到**
        """
        proc = self.br.run_compat(
            [self.sys.executable, '-c', 'raise SystemExit(5)'], timeout=10)
        self.assertEqual(proc.returncode, 5)
        res = self.br.run_bounded(
            [self.sys.executable, '-c', 'raise SystemExit(5)'], timeout=10)
        self.assertTrue(res['ran'],
                        '⚠⚠⚥⚠▣ **它跑过了 ⇒ `ran` 必须是 True**')
        self.assertEqual(res['status'], self.br.STATUS_FAILED)


class TestOutOfScopeDebtIsDeclared(unittest.TestCase):
    """⚠⚠⚥ **范围外的债必须被点名**（⚠ 静默的范围外 = 未来的洞）。"""

    def test_out_of_scope_trap_files_are_declared(self):
        """⚠⚠⚥ **范围外新增一个陷阱文件 ⇒ 立刻炸**（⚠ 债只许缩不许长）。"""
        found = set()
        for top in DEFERRED_SCOPE:
            for path in _py_files(ROOT, top):
                if _trap_sites(path, only_posix=True):
                    found.add(_rel(path))
        unexpected = sorted(found - DECLARED_DEBT)
        self.assertEqual(
            unexpected, [],
            '⚠⚠⚥⚠▣ **范围外新增了 POSIX 陷阱**（⚠ 要么迁进范围内，要么先登记）：\n  '
            + '\n  '.join(unexpected))

    def test_declared_debt_did_not_shrink_silently(self):
        """⚠⚠⚥ **登记过的债被修掉了 ⇒ 要改登记**（⚠ 不许留一个空条目）。"""
        found = set()
        for top in DEFERRED_SCOPE:
            for path in _py_files(ROOT, top):
                if _trap_sites(path, only_posix=True):
                    found.add(_rel(path))
        stale = sorted(DECLARED_DEBT - found)
        self.assertEqual(
            stale, [],
            '⚠⚠⚥ **这些登记过的债已经不存在了**（⚠ 请更新 `DECLARED_DEBT`）：\n  '
            + '\n  '.join(stale))

    def test_every_scope_has_a_reason(self):
        """⚠⚠⚥ **每一类范围都要有理由**（⚠ 空白 = 未来会被当成「没人管」）。"""
        for name, reason in DEFERRED_SCOPE.items():
            self.assertTrue(reason.strip(), '⚠ `%s` 缺理由' % name)
            self.assertTrue(os.path.isdir(os.path.join(ROOT, name)),
                            '⚠ `%s` 不存在' % name)
        for name, reason in NOT_OUR_CODE.items():
            self.assertTrue(reason.strip(), '⚠ `%s` 缺理由' % name)
            self.assertTrue(os.path.isdir(os.path.join(ROOT, name)),
                            '⚠ `%s` 不存在' % name)


if __name__ == '__main__':
    unittest.main()
