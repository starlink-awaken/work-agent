"""**模块卫生合同**：模块名被当属性根用了，却既没 import 也没绑定 —— 那就是 `NameError`。

⚠⚠⚥⚠▣⚠▣ **§5.115 为什么要有这个文件**（⚠ **一个被 CI 抓到的洞**） ——

  ⚠ **本波把 84 处 `subprocess.run(timeout=)` 换成共享实现那个形状**，
  ⚠ **其中一处要在 `scripts/project_check.py` 里接 `sys.path`**
  ⇒ ⇒ ⚠ **而那个文件原本【既没 `import sys` 也没 `import os`】**
  ⇒ ⇒ ⚠ **⇒ 文件一跑就 `NameError`** ⇒ ⇒ ⚠ **CI 挂了（8 秒就红）**

  ⚠⚠⚥ **⚠ 而本地 2159 项合同测试【全绿也没抓到】** ——
    ⚠ **因为没有一条判据会把它【当脚本跑】**
    ⇒ ⇒ ⚠ **⇒ 这是一类【本地看不见、只有 CI 看得见】的洞**
    ⇒ ⇒ ✅ **⇒ 本文件把这类洞变成【本地也看得见】**

⚠⚠⚥ **⚠ 判据不许只看「用了却没 import」** ——
  ⚠ **局部变量会遮蔽模块名**（⚠ `stat = (...)` ⇒ ⚠ 那不是 `import stat` 缺失）
  ⇒ ⇒ ⚠ **⇒ 判据必须问：「这个名字在这个模块里【有没有被绑定】」**
  ⇒ ⇒ ⚠ **没绑定 ＋ 当属性根用 ⇒ 那才是真洞**
"""
from __future__ import annotations

import ast
import importlib.util
import io
import os
import subprocess
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ⚠ 标准库模块名（⚠ 够用即可：⚠ 目标是抓「忘了 import 标准库」这一类）
STDLIB = set('''argparse ast asyncio base64 collections copy csv dataclasses datetime
difflib enum errno fcntl filecmp fnmatch fractions ftplib functools glob gzip hashlib
hmac http imaplib importlib inspect io itertools json keyword logging math mimetypes
multiprocessing os pathlib pickle platform pprint queue random re shlex shutil signal
smtplib socket sqlite3 ssl statistics string struct subprocess sys tarfile tempfile
textwrap threading time traceback types typing unittest urllib uuid warnings weakref
xml zipfile'''.split())


def _py_files():
    """⚠ **仓里维护的 Python 文件**（⚠ `scripts/` ＋ `tests/`）。"""
    out = []
    for top in ('scripts', 'tests'):
        for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, top)):
            dirnames[:] = [d for d in dirnames
                           if d != '__pycache__' and not d.startswith('.')]
            for fn in sorted(filenames):
                if fn.endswith('.py'):
                    out.append(os.path.join(dirpath, fn))
    return sorted(out)


def _bound_names(tree):
    """⚠ **这个模块里【绑定】了哪些名字**。"""
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                names.add(a.asname or a.name.split('.')[0])
        elif isinstance(node, ast.ImportFrom):
            for a in node.names:
                names.add(a.asname or a.name)
            if node.module:
                names.add(node.module.split('.')[0])
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
            args = getattr(node, 'args', None)
            if args is not None:
                for a in (list(args.args) + list(args.posonlyargs)
                          + list(args.kwonlyargs)):
                    names.add(a.arg)
                if args.vararg:
                    names.add(args.vararg.arg)
                if args.kwarg:
                    names.add(args.kwarg.arg)
        elif isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            names.add(node.id)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            names.add(node.name)
        elif isinstance(node, ast.Global):
            names.update(node.names)
    return names


def _attribute_roots(tree):
    """⚠ **哪些名字被当作【属性根】用了**（⚠ `X.y` 里的 X）。"""
    roots = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            roots.add(node.value.id)
    return roots


class TestNoUnboundStdlibName(unittest.TestCase):
    """⚠⚠⚥⚠▣ **当属性根用的标准库名，必须 import 过或在模块里绑定过**。"""

    def test_every_module_has_no_unbound_stdlib_root(self):
        """⚠⚠⚥ **全仓扫一遍**（⚠ 判据是【形状】⇒ AST ⇒ ⚠ 不受注释干扰）。"""
        bad = []
        for path in _py_files():
            rel = os.path.relpath(path, ROOT).replace(os.sep, '/')
            with io.open(path, encoding='utf-8') as fh:
                tree = ast.parse(fh.read())
            bound = _bound_names(tree)
            roots = _attribute_roots(tree)
            for name in sorted(roots & STDLIB):
                if name not in bound:
                    bad.append('%s：%s 当属性根用，但既没 import 也没绑定' % (rel, name))
        self.assertEqual(
            bad, [],
            '⚠⚠⚥⚠▣ **这些名字会在运行时报 `NameError`**（⚠ 本波就被 CI 抓到一次）：\n  '
            + '\n  '.join(bad))

    def test_project_check_module_body_loads(self):
        """⚠⚠⚥⚠▣ **`scripts/project_check.py` 的模块体必须能加载**。

        ⚠ **为什么单独有一条** ——
          ⚠ **它就是 CI 的第一道闸** ⇒ ⇒ ⚠ **它一坏 ⇒ 整条 CI 8 秒就红**
          ⚠ ⇒ ⇒ ⚠ **而它坏了【本地 2159 项合同测试全绿也看不见】**
        ⚠ ⇒ ⇒ ✅ **⇒ 这里显式把它当模块加载一次**（⚠ 只跑模块体，⚠ 不跑 `main()`）
        """
        path = os.path.join(ROOT, 'scripts', 'project_check.py')
        spec = importlib.util.spec_from_file_location('wa65_project_check', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)      # ⚠ 只执行模块体（⚠ `main()` 在 __main__ 守卫里）
        self.assertTrue(hasattr(module, 'main'),
                        '⚠⚠⚥⚠▣ `project_check.py` 的模块体没加载出 `main()`')

    def test_the_scan_actually_catches_the_bug(self):
        """⚠⚠⚥⚠▣ **判据自己必须有效**（⚠ 否则它就是个空转的检查）。

        ⚠ **拿一个【故意缺 import】的片段喂给它** ⇒ ⇒ ⚠ **必须报出来**
        """
        src = ('import os\n'
               'def f():\n'
               '    return sys.path.dirname(__file__)\n')
        tree = ast.parse(src)
        bound = _bound_names(tree)
        roots = _attribute_roots(tree)
        missing = sorted(roots & STDLIB - bound)
        self.assertEqual(missing, ['sys'],
                         '⚠⚠⚥⚠▣ **判据自己坏了**（⚠ 它该报出 `sys` 却没报）')


if __name__ == '__main__':
    unittest.main()
