"""**CI 合同**：① 每份测试文件都必须接进 CI ② 依赖声明必须单一来源。

⚠⚠⚠ **§5.52 为什么要有这个文件**：

① **有合同测试，但从不起作用** —— 本仓约定是
   「**每个探针配合同测试 ＋ 变异验证 ＋ 接 CI**」，
   实测却有 **6 份测试文件从来没出现在 CI 里**
   （`test_channel_probe` / `test_home_domain_probe` / `test_infra_node_type` /
   `test_node_alerts` / `test_planning_probe` / `test_thermal_guard`）
   ⇒ 它们**测错了也不会有人知道**。
② **依赖声明散落在 workflow 里** ⇒ 本机没有任何声明
   ⇒ 「每台机器自己猜装什么」⇒ **同一次提交在两台机器上读数不同**
   （MBP 上 25 条红）⇒ ⇒ **「套件全绿」只对 mini 成立**。

⇒ ⇒ 这两条都要**被机检钉住**，不然下一个提交又会把它们删掉。
"""
from __future__ import annotations

from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / '.github/workflows/project-check.yml'
REQUIREMENTS = ROOT / 'requirements-dev.txt'

# ⚠ **标准库模块名** —— 必须**按运行中的解释器**推导，不能写死一份名单：
#   ① `sys.stdlib_module_names` 只在 **3.10+** 有（**3.9 没有** ⇒ MBP 的系统 python3）
#   ② 就算写死一份名单，也**永远追不上**新版本新增的模块
#      （实测踩过：`asyncio` 不在名单里 ⇒ 在 3.9 上被误判成「第三方依赖」）
# ⇒ ⇒ **两个来源取并集**：属性（若有）＋ **标准库目录的实际清单**
#     （`sysconfig.get_paths()['stdlib']`）⇒ **每个版本都精确**。
_STDLIB = set(getattr(sys, 'stdlib_module_names', ()))
try:
    import sysconfig
    import os as _os
    _stdlib_dir = sysconfig.get_paths().get('stdlib')
    if _stdlib_dir and _os.path.isdir(_stdlib_dir):
        for _entry in _os.listdir(_stdlib_dir):
            if _entry.startswith('.') or _entry == '__pycache__':
                continue
            if _entry.endswith('.py'):
                _STDLIB.add(_entry[:-3])
            elif _os.path.isdir(_os.path.join(_stdlib_dir, _entry)):
                _STDLIB.add(_entry)
except Exception:  # pragma: no cover - sysconfig 不可用时的兜底
    pass
_STDLIB |= {
    '__future__', 'argparse', 'ast', 'base64', 'codecs', 'collections',
    'contextlib', 'copy', 'csv', 'datetime', 'difflib', 'fnmatch', 'functools',
    'glob', 'gzip', 'hashlib', 'hmac', 'http', 'importlib', 'inspect', 'io',
    'itertools', 'json', 'keyword', 'linecache', 'logging', 'math',
    'mimetypes', 'mmap', 'os', 'pathlib', 'platform', 'pprint', 'random', 're',
    'secrets', 'shlex', 'shutil', 'signal', 'socket', 'sqlite3', 'ssl', 'stat',
    'string', 'subprocess', 'sys', 'tarfile', 'tempfile', 'textwrap',
    'threading', 'time', 'traceback', 'types', 'typing', 'unittest', 'urllib',
    'uuid', 'warnings', 'weakref', 'xml', 'zipfile', 'dataclasses', 'enum',
    'statistics', 'concurrent', 'queue', 'ctypes', 'email', 'html', 'plistlib',
    'pwd', 'zoneinfo', 'calendar', 'tokenize', 'tomllib', 'builtins', 'db',
    'alerts', 'collectors', 'main', 'asyncio', 'contextvars', 'graphlib',
    'multiprocessing', 'venv', 'curses', 'doctest', 'pdb', 'distutils',
    'idlelib', 'tkinter', 'turtle', 'wsgiref', 'xmlrpc', 'ensurepip',
    'encodings', 'site', 'site-packages', 'lib2to3',
    # macOS/BSD 标准库；Linux CI 不安装它，但依赖扫描不许把它误报为 pip 依赖。
    'fcntl',
}


def _read(path: Path) -> str:
    return path.read_text(encoding='utf-8')


def _third_party_modules():
    """全仓的第三方 import（**排除标准库与本仓自有模块**）。"""
    found = set()
    for sub in ('scripts', 'lib', 'tests'):
        base = ROOT / sub
        if not base.is_dir():
            continue
        for py in base.rglob('*.py'):
            if '.venv' in py.parts:
                continue
            text = _read(py)
            for match in re.finditer(r'^\s*(?:import|from)\s+([A-Za-z_][\w.]*)',
                                     text, re.MULTILINE):
                top = match.group(1).split('.')[0]
                if top in _STDLIB:
                    continue
                # ⚠ 本仓自有模块：`lib/` `scripts/` 下的**同名文件或包**
                # ⚠⚠ 2026-12-01 补 `ops/` 递归子目录：2026-11-23 战役起
                #   `ops/fleet-setup/`、`ops/235h-field/` 下也有被 tests
                #   经 sys.path 指入的仓内模块(fleet_setup/fs_ops/…) ⇒ 不认就误判第三方
                if any((ROOT / sub / top).exists()
                       or (ROOT / sub / (top + '.py')).exists()
                       or (ROOT / top).exists()
                       or (ROOT / (top + '.py')).exists()
                       for sub in ('scripts', 'lib', 'tests')) \
                   or any(m.is_file() and m.name in (top, top + '.py')
                          for m in (ROOT / 'ops').rglob('*')):
                    continue
                if top in ('lib', 'scripts', 'tests'):
                    continue
                found.add(top)
    return found


class CICoversEveryTestFile(unittest.TestCase):
    """① **每份测试文件都必须出现在 CI 里** —— 否则它测错了也没人知道。"""

    def test_every_test_file_is_referenced_by_the_workflow(self):
        workflow = _read(WORKFLOW)
        missing = []
        for py in sorted((ROOT / 'tests').glob('test_*.py')):
            if py.name not in workflow:
                missing.append(py.name)
        self.assertEqual(missing, [],
                         '⚠⚠ 这些合同测试**没接进 CI** ⇒ 从不起作用：%s' % missing)

    def test_workflow_actually_runs_each_referenced_test(self):
        """⚠⚠ **光提到文件名不算** —— 必须**真的作为一条命令跑**。"""
        workflow = _read(WORKFLOW)
        for py in sorted((ROOT / 'tests').glob('test_*.py')):
            self.assertIn('-p %s' % py.name, workflow,
                          '⚠⚠ %s 只是被提到、没被当成测试跑' % py.name)


class DependenciesHaveOneSource(unittest.TestCase):
    """② **依赖声明只能有一处** —— `requirements-dev.txt`。"""

    def test_requirements_file_exists_and_declares_pyyaml(self):
        self.assertTrue(REQUIREMENTS.exists(),
                        '⚠⚠ 缺 requirements-dev.txt ⇒ 依赖没有声明处')
        text = _read(REQUIREMENTS)
        self.assertIn('PyYAML', text)

    def test_workflow_installs_from_the_requirements_file(self):
        workflow = _read(WORKFLOW)
        self.assertIn('-r requirements-dev.txt', workflow)

    def test_workflow_does_not_pin_dependencies_inline(self):
        """⚠⚠ **不许在 workflow 里直接钉版本** —— 那会让本机没有声明处。"""
        workflow = _read(WORKFLOW)
        self.assertNotRegex(workflow, r'pip install[^\n]*(PyYAML|pytest)',
                            '⚠⚠ workflow 里直接钉依赖 ⇒ 声明散落 ⇒ 每台机器各自猜')

    def test_every_third_party_import_is_declared(self):
        """⚠⚠ **凡是第三方 import，都必须出现在声明里** —— 不然换台机器就是另一个读数。"""
        declared = _read(REQUIREMENTS).lower()
        # `PyYAML` ⇒ 模块名 `yaml`
        module_to_dist = {'yaml': 'pyyaml'}
        undeclared = []
        for mod in sorted(_third_party_modules()):
            dist = module_to_dist.get(mod, mod)
            if dist not in declared:
                undeclared.append(mod)
        self.assertEqual(undeclared, [],
                         '⚠⚠ 这些第三方依赖没在 requirements-dev.txt 里声明：%s'
                         % undeclared)


if __name__ == '__main__':
    unittest.main()
