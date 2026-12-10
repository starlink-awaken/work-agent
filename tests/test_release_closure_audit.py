"""**发布清单闭包 ⇄ 发布物可加载性 审计的合同测试**（§5.125）。

⚠⚠⚥⚠▣ **这一波问的是「照现在这份清单发布，发布出来的那份，跑起来吗」** ——

⚠ `scripts/release_closure_audit.py` 审的是**发布清单自己的自洽性**
⚠ **⇒ ⇒ 而 §5.123 证明了「发布器忠实搬了清单那 12 个文件」**
⚠ **⇒ ⇒ ⚠ 而「发布器忠实」并不推出「发布物能被加载」**
⚠ **⇒ ⇒ ⚠ 实测：照现在这份清单发布 ⇒ `ModuleNotFoundError`**

⇒ ⇒ **本文件是 CI 上的真闸**（⚠ 仓内纪律：只产读数、不判红 ⇒ ⇒ 判红的是合同测试）。

⚠⚠⚥ **本文件要盯住的九条纪律** ——

① **清单不许在本仓复制一份**（⚠ 必须从发布器里读 ⇒ ⇒ **那份清单会腐**）
② **债台账不许复制一份**（⚠ 必须从 §5.119 的逐处登记里读）
③ **模块名 ↔ 清单里的【路径】不是一回事**（⚠ `studio_config` vs `ops/studio/studio_config.py`
   ⇒ ⇒ **必须按 basename 去 `.py` 来比** ⇒ ⇒ **否则 6 个假缺口 ⇒ ⇒ 假红比不判更坏**）
④ **兄弟导入（⚠ `from studio_config import …`）不算缺口**（⚠ 它是同目录的）
⑤ **⚠⚠⚥ 隔离模拟必须【像真跑一样】**（⚠ 兄弟目录要进 `sys.path`）
   ⇒ ⇒ **否则会报假缺口**（⚠ 第一版模拟就报了 2 个假缺口 ⇒ ⇒ **本文件必须抓得住**）
⑥ **模拟只跑仓内当前代码的副本**（⚠ **绝不执行部署态快照里的任何脚本** ⇒ §5.122 纪律）
⑦ **模拟不跑 `__main__`**（⚠ 无副作用）
⑧ **只读**（⚠ 不写仓内任何文件；⚠ 副本落 `/tmp` 且**用完即删**）
⑨ **⚠ 缺口只许缩不许长**（⚠ 真仓断言：实测缺口 ＝ 已登记缺口）

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带清单 ＋ 夹具模块 ＋ 夹具债台账 ⇒ ⇒ **不读机器状态**
⇒ ⇒ **两台机跑出来的数必须一样**。
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'release_closure_audit.py'

# ⚠⚠⚥⚠▣ **⚠ 子进程一律走共享实现**（§5.115）——
# ⚠ **⚠ 连夹具里也不许用 `subprocess.run(timeout=)`**（⚠ POSIX 陷阱形状）
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))


def load_module():
    spec = importlib.util.spec_from_file_location('release_closure_audit',
                                                  SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


# ══════════════════════════════════════════════════════════════
#  夹具
# ══════════════════════════════════════════════════════════════

#: ⚠ **⚠ 夹具的清单**（⚠ ⚠ **⚠ 必须真的像它要抓的那个形状**）
#: ⚠ **① `pkg/mod_a.py` import `mod_b`（⚠ 兄弟导入 · ⚠ 两者都在清单里）**
#: ⚠ **② `pkg/mod_c.py` import `mod_missing`（⚠ ⚠ **⚠ 那个不在清单里**）**
#: ⚠ **③ `pkg/mod_d.py` import `mod_a`（⚠ 兄弟导入 · ⚠ 在清单里）**
FIXTURE_FILES = {
    'pkg/mod_a.py': 'import mod_b\n\nVALUE_A = 1\n',
    # ⚠⚠⚥ **⚠ `mod_b` 里有【一个标准库 import】** ⇒ ⇒ 用来抓
    # ⚠ **「本地依赖判定被拆开」那个变异**（⚠ 标准库 import 不许被算成本地依赖）
    'pkg/mod_b.py': 'import json\n\nVALUE_B = 2\n',
    'pkg/mod_c.py': 'import mod_missing\n\nVALUE_C = 3\n',
    'pkg/mod_d.py': 'import mod_a\n\nVALUE_D = 4\n',
    'pkg/other.py': 'VALUE_OTHER = 5\n',
    # ⚠⚠⚥ **⚠ `mod_missing` 【仓内存在 · 不在清单里】** —— ⚠ 真仓的缺口正是这个形状
    # ⚠ **（⚠ 仓内 `_bounded_read.py` 存在 · ⚠ 不在 `RELEASE_FILES` 里）**
    'pkg/mod_missing.py': 'VALUE_MISSING = 6\n',
    # ⚠⚠⚥ **⚠ 带 `__main__` 守卫的模块** ⇒ ⇒ 用来抓「模拟跑了 main」
    # ⚠ **（⚠ 模拟必须只执行模块体 ⇒ ⇒ 不许跑这个守卫）**
    'pkg/has_main.py': (
        'if __name__ == "__main__":\n'
        '    raise RuntimeError("模拟跑了 main 守卫")\n'
        'VALUE_MAIN = 7\n'),
}

#: ⚠ **夹具的清单**（⚠ 4 个文件在清单里 · ⚠ `mod_missing` 不在）
FIXTURE_MANIFEST = (
    'pkg/mod_a.py',
    'pkg/mod_b.py',
    'pkg/mod_c.py',
    'pkg/mod_d.py',
    'pkg/has_main.py',
)

#: ⚠ **夹具的债台账**（⚠ 形如 §5.119 的逐处登记）
FIXTURE_DEBT = {
    ('pkg/mod_a.py', 'do_thing', 'run-no-timeout'): 2,
    ('pkg/other.py', 'do_other', 'run-no-timeout'): 3,
}


class Fixture(object):
    """⚠ **⚠ 一个完整的夹具**（⚠ 清单 ＋ 模块 ＋ 债台账）。"""

    def __init__(self, base):
        self.base = Path(base)
        self.repo = self.base / 'repo'
        (self.repo / 'pkg').mkdir(parents=True)
        for rel, body in FIXTURE_FILES.items():
            (self.repo / rel).write_text(body, encoding='utf-8')

    def audit(self, **kwargs):
        params = {'root': str(self.repo),
                  'manifest': FIXTURE_MANIFEST,
                  'debt': FIXTURE_DEBT}
        params.update(kwargs)
        return AUDIT.audit(**params)


def tree_state(root):
    """⇒ 目录指纹（⚠ 用来证明「只读」）。"""
    out = {}
    for path in sorted(Path(root).rglob('*')):
        if path.is_file():
            out[path.relative_to(root).as_posix()] = path.stat().st_size
    return out


# ══════════════════════════════════════════════════════════════
#  ① 三份登记（⚠ 全是读出来的）
# ══════════════════════════════════════════════════════════════

class TestSingleSource(unittest.TestCase):
    """⚠ **⚠ 三份登记都不许在本仓复制一份**。"""

    def test_the_manifest_is_read_from_the_publisher(self):
        """⚠⚠⚥ **⚠ 唯一真源 ＝ `build-release.py` 的 `RELEASE_FILES`**。"""
        from test_bounded_subprocess_contract import _release_manifest_files
        self.assertEqual(tuple(AUDIT.manifest_files()),
                         tuple(_release_manifest_files()))
        self.assertGreater(len(AUDIT.manifest_files()), 0)

    def test_the_debt_registry_is_read_not_copied(self):
        """⚠⚠⚥ **⚠ 债台账 ＝ §5.119 的逐处登记**（⚠ 复制的那份会腐）。"""
        from test_bounded_subprocess_contract import DECLARED_DEBT
        self.assertEqual(AUDIT.declared_debt(), dict(DECLARED_DEBT))

    def test_the_script_reuses_the_repo_contract_module(self):
        """⚠⚠⚥ **⚠ 复用仓内那份唯一真源**（⚠ `唯一实现不许复制`）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) \
                    and node.module == 'test_bounded_subprocess_contract':
                imported.update(alias.name for alias in node.names)
        self.assertIn('_release_manifest_files', imported)
        self.assertIn('DECLARED_DEBT', imported)


# ══════════════════════════════════════════════════════════════
#  ② 依赖闭包（⚠ 含假红防线）
# ══════════════════════════════════════════════════════════════

class TestClosureGaps(unittest.TestCase):
    """⚠ **⚠ 缺口必须【逐个点名】，⚠ 且不许有假缺口**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_only_the_missing_dependency_is_a_gap(self):
        data = self.fx.audit()
        gaps = {(g['importer'], g['module']) for g in data['closure_gaps']}
        self.assertEqual(gaps, {('pkg/mod_c.py', 'mod_missing')})

    def test_a_sibling_import_is_not_a_gap(self):
        """⚠⚠⚥⚠▣ **⚠ 假红防线**：⚠ `mod_a` import `mod_b`（⚠ 同目录 · ⚠ 在清单里）
        ⇒ ⇒ **不许被报成缺口**。
        """
        data = self.fx.audit()
        importers = {g['importer'] for g in data['closure_gaps']}
        self.assertNotIn('pkg/mod_a.py', importers)
        self.assertNotIn('pkg/mod_d.py', importers)

    def test_the_gap_names_the_repo_path(self):
        data = self.fx.audit()
        gap = data['closure_gaps'][0]
        self.assertEqual(gap['module'], 'mod_missing')
        self.assertEqual(gap['repo_paths'], ['pkg/mod_missing.py'])
        self.assertIs(gap['in_manifest'], False)

    def test_a_module_in_the_manifest_under_another_path_is_not_a_gap(self):
        """⚠⚠⚥ **⚠ 模块名 ↔ 清单里的【路径】不是一回事**。

        ⚠ **⚠ 清单里写的是 `pkg/mod_b.py`，⚠ 而 import 写的是 `mod_b`**
        ⇒ ⇒ **必须按 basename 去 `.py` 来比** ⇒ ⇒ **否则每个兄弟导入都会变成假缺口**。
        """
        index = AUDIT.module_index(self.fx.repo)
        self.assertIn('mod_b', index)
        self.assertEqual(index['mod_b'], ['pkg/mod_b.py'])
        data = self.fx.audit()
        self.assertEqual(data['summary']['closure_gaps_total'], 1)

    def test_an_unreadable_manifest_file_is_undetermined(self):
        """⚠⚠⚥ **⚠ 读不到 ≠ 没有**（⚠ 不可判不许折成 0）。"""
        (self.fx.repo / 'pkg' / 'mod_d.py').unlink()
        data = self.fx.audit()
        self.assertEqual(data['summary']['closure_undetermined_total'], 1)
        self.assertEqual(data['summary']['closure_gaps_total'], 1)

    def test_the_release_is_not_self_consistent_when_a_gap_exists(self):
        """⚠⚠⚥ **⚠ 有缺口 ⇒ ⇒ 发布物【不】自洽**（⚠ 不许恒真）。"""
        data = self.fx.audit()
        self.assertIs(data['summary']['published_release_self_consistent'],
                      False)

    def test_a_clean_manifest_has_no_gaps(self):
        """⚠ **⚠ 清单齐了 ⇒ ⇒ 零缺口**（⚠ 夹具只留齐的那几个）。"""
        data = self.fx.audit(manifest=('pkg/mod_a.py', 'pkg/mod_b.py',
                                       'pkg/mod_d.py'))
        self.assertEqual(data['summary']['closure_gaps_total'], 0)


# ══════════════════════════════════════════════════════════════
#  ③ 隔离模拟（⚠ 必须像真跑一样）
# ══════════════════════════════════════════════════════════════

class TestLoadability(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 隔离模拟必须【像真跑一样】**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_sibling_import_loads(self):
        """⚠⚠⚥⚠▣ **⚠ 假红防线（最尖锐的那条）** ——
        ⚠ **⚠ `mod_a` import `mod_b`（⚠ 兄弟导入）⇒ ⇒ 模拟必须能加载它**。
        ⚠ **⚠ 若模拟漏了「兄弟目录进 `sys.path`」⇒ ⇒ 它会报假缺口 ⇒ ⇒ 本条红**。
        """
        data = self.fx.audit()
        states = {r['file']: r['state'] for r in data['load_results']}
        self.assertEqual(states.get('pkg/mod_a.py'), 'LOADS')
        self.assertEqual(states.get('pkg/mod_d.py'), 'LOADS')

    def test_the_missing_dependency_fails_to_load(self):
        data = self.fx.audit()
        states = {r['file']: r['state'] for r in data['load_results']}
        self.assertEqual(states.get('pkg/mod_c.py'), 'FAILS')

    def test_the_failure_names_the_missing_module(self):
        data = self.fx.audit()
        row = [r for r in data['load_results']
               if r['file'] == 'pkg/mod_c.py'][0]
        self.assertIn('mod_missing', row['detail'] or '')

    def test_the_loader_does_not_run_main(self):
        """⚠⚠⚥⚠▣ **⚠ 模拟不跑 `__main__`**（⚠ 无副作用）。

        ⚠ **⚠ 靶子：⚠ 夹具里那个 `pkg/has_main.py` 的 `__main__` 守卫会抛**
        ⇒ ⇒ **若模拟跑了 main ⇒ ⇒ 它加载失败 ⇒ ⇒ 本条红**
        """
        self.assertIn("__not_main__", AUDIT.LOADER)
        data = self.fx.audit()
        states = {r['file']: r['state'] for r in data['load_results']}
        self.assertEqual(states.get('pkg/has_main.py'), 'LOADS')

    def test_the_loader_puts_the_sibling_directory_on_sys_path(self):
        """⚠⚠⚥⚠▣ **⚠ 这是「像真跑一样」的那一处**（⚠ 兄弟导入靠它）。"""
        self.assertIn('sys.path.insert(0, sys.argv[1])', AUDIT.LOADER)

    def test_the_simulation_directory_is_removed(self):
        """⚠⚠⚥ **⚠ 副本用完即删**（⚠ 不留残迹）。"""
        before = set(os.listdir(tempfile.gettempdir()))
        self.fx.audit()
        after = set(os.listdir(tempfile.gettempdir()))
        left = [n for n in (after - before) if n.startswith('wa-release-closure-')]
        self.assertEqual(left, [], '⚠⚠⚥ **隔离副本留残迹了**')

    def test_the_runner_is_injectable(self):
        """⚠ **⚠ 通道可注入**（⚠ 夹具可测 · ⚠ 真机可换）。"""
        seen = {}

        def fake(cmd, cwd, timeout):
            seen['cmd'] = cmd
            seen['cwd'] = cwd
            seen['timeout'] = timeout
            return type('P', (object,), {
                'returncode': 0, 'stdout': '', 'stderr': ''})()

        data = self.fx.audit(runner=fake)
        self.assertEqual(data['summary']['load_failures_total'], 0)
        self.assertTrue(seen['cmd'])

    def test_a_failing_runner_is_undetermined_not_a_failure(self):
        """⚠⚠⚥ **⚠ 通道跑不起来 ⇒ ⇒ 不可判**（⚠ 不是「加载失败」）。"""
        def boom(cmd, cwd, timeout):
            raise OSError('通道断了')

        data = self.fx.audit(runner=boom)
        self.assertEqual(data['summary']['load_failures_total'], 0)
        self.assertEqual(data['summary']['load_undetermined_total'], 5)


# ══════════════════════════════════════════════════════════════
#  ④ 清单 ∩ 债台账
# ══════════════════════════════════════════════════════════════

class TestDebtOverlap(unittest.TestCase):
    """⚠ **⚠ 每次发布都会带出去的债**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_only_the_files_in_the_manifest_are_counted(self):
        data = self.fx.audit()
        files = {r['file'] for r in data['debt_in_manifest']}
        self.assertEqual(files, {'pkg/mod_a.py'})

    def test_the_debt_is_named_site_by_site(self):
        """⚠⚠⚥ **⚠ 逐处点名**（⚠ 函数 ＋ 形状 ＋ 处数）。"""
        data = self.fx.audit()
        row = data['debt_in_manifest'][0]
        self.assertEqual(row['file'], 'pkg/mod_a.py')
        self.assertEqual(row['func'], 'do_thing')
        self.assertEqual(row['shape'], 'run-no-timeout')
        self.assertEqual(row['count'], 2)
        self.assertEqual(data['summary']['debt_in_manifest_total'], 2)

    def test_a_manifest_without_debt_reports_zero(self):
        data = self.fx.audit(manifest=('pkg/mod_b.py',))
        self.assertEqual(data['summary']['debt_in_manifest_total'], 0)
        self.assertEqual(data['summary']['debt_in_manifest_files'], [])


# ══════════════════════════════════════════════════════════════
#  ⑤ 纪律
# ══════════════════════════════════════════════════════════════

class TestDiscipline(unittest.TestCase):
    """⚠ **⚠ 判据本身的纪律**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_audit_writes_nothing_into_the_repo(self):
        """⚠⚠⚥⚠▣ **⚠ 只读**（⚠ 不写仓内任何文件）。"""
        before = tree_state(self.fx.repo)
        self.fx.audit()
        after = tree_state(self.fx.repo)
        self.assertEqual(before, after)

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥ **⚠ 不加 `--fail-on-*` 面**（⚠ ⇒ ⇒ 门禁面仍是 41）。

        ⚠⚠⚥⚠▣ **⚠ 必须用 AST** —— ⚠ 文本扫会把 docstring 里的提及算进去
        （⚠ §5.65 的坑）。
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        flags = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                    and node.func.attr == 'add_argument':
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        flags.append(arg.value)
        self.assertEqual([f for f in flags if f.startswith('--fail-on')], [])

    def test_the_script_does_not_use_the_subprocess_run_family(self):
        """⚠⚠⚥ **⚠ 走共享实现**（⚠ §5.115）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        bad = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in (
                    'run', 'check_output', 'check_call'):
                if isinstance(node.value, ast.Name) and node.value.id == 'subprocess':
                    bad.append(node.lineno)
        self.assertEqual(bad, [])

    def test_the_script_uses_the_shared_bounded_reader(self):
        """⚠⚠⚥ **⚠ §5.115 的唯一真源**（⚠ 不许自己起子进程）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name)
        self.assertIn('_bounded_read', imported)

    def test_the_simulation_never_touches_the_deployed_snapshot(self):
        """⚠⚠⚥⚠▣ **⚠ 只跑【仓内当前代码】的副本**（⚠ §5.122 纪律）。

        ⚠ **⚠ 绝不许执行【部署态快照】里的任何脚本** ⇒ ⇒ **判据里不许出现那个路径**。
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            src = fh.read()
        tree = ast.parse(src)
        literals = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                literals.append(node.value)
        for literal in literals:
            self.assertNotIn('.local/share/work-agent/releases', literal)

    def test_main_returns_zero(self):
        """⚠⚠⚥ **⚠ 只产读数、不判红 ⇒ ⇒ 永远 exit 0**。"""
        self.assertEqual(AUDIT.main(['--root', str(self.fx.repo)]), 0)

    def test_json_output_is_parseable(self):
        """⚠⚠⚥ **⚠ `--json` 的输出必须能被机器读**（⚠ 不许混进度行）。"""
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            AUDIT.main(['--json', '--root', str(self.fx.repo)])
        finally:
            sys.stdout = old
        data = json.loads(buf.getvalue())
        self.assertEqual(data['audit'], 'release_closure_audit')
        self.assertIn('measured_from', data['provenance'])
        self.assertIn('machine_id', data['provenance'])

    def test_render_does_not_crash_on_an_empty_manifest(self):
        data = self.fx.audit(manifest=())
        text = AUDIT.render(data)
        self.assertIn('发布', text)

    def test_render_says_undetermined_when_the_simulation_is_off(self):
        """⚠⚠⚥ **⚠ 没跑模拟 ⇒ ⇒ 那一层不可判**（⚠ 不是「通过」）。"""
        data = self.fx.audit(simulate=False)
        self.assertIsNone(data['summary']['published_release_self_consistent'])
        self.assertIn('不可判', AUDIT.render(data))


# ══════════════════════════════════════════════════════════════
#  ⑥ 真仓断言（⚠ 那才是 CI 上的真闸）
# ══════════════════════════════════════════════════════════════

#: ⚠⚠⚥⚠▣ **⚠ 已登记的闭包缺口**（⚠ **只许缩不许长** ⇒ 修好之后必须改这里）
#: 历史缺口 `_bounded_read` 与 `_plist_reader` 已加入候选清单。
KNOWN_CLOSURE_GAPS = ()

#: ⚠ **⚠ 已登记的加载失败**（⚠ 与上面同一批）
KNOWN_LOAD_FAILURES = ()


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。
    """

    def test_gateway_loads_from_release_manifest(self):
        data = AUDIT.audit()
        rows = [r for r in data['load_results']
                if r['file'] == 'scripts/model_gateway_probe.py']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['state'], 'LOADS', rows[0]['detail'])

    def test_the_repo_manifest_is_readable(self):
        """⚠⚠⚥ **⚠ 真仓里清单也读得出来**（⚠ 判据没偷偷换源）。"""
        self.assertGreaterEqual(len(AUDIT.manifest_files()), 1)

    def test_the_measured_gaps_equal_the_registered_gaps(self):
        """⚠⚠⚥⚠▣ **⚠ 缺口只许缩不许长**（⚠ 照 §5.119 的纪律）。

        ⚠ **⚠ 实测缺口 ＝ 已登记缺口** ⇒ ⇒ **新缺口 ⇒ CI 红 ⇒ 必须先登记**
        ⚠ **⚠ 而缺口被修掉 ⇒ CI 红 ⇒ 必须把登记删掉** ⇒ ⇒ **不许悄悄留着一条过期登记**
        """
        data = AUDIT.audit()
        gaps = {(g['importer'], g['module']) for g in data['closure_gaps']}
        self.assertEqual(
            gaps, set(KNOWN_CLOSURE_GAPS),
            '⚠⚠⚥⚠▣ **闭包缺口对不上已登记的**（⚠ 新缺口 ⇒ 先登记；'
            '⚠ 修掉了 ⇒ 删登记）')

    def test_the_measured_load_failures_equal_the_registered_ones(self):
        """⚠⚠⚥ **⚠ 加载失败也只许缩不许长**。"""
        data = AUDIT.audit()
        failures = tuple(sorted(r['file'] for r in data['load_results']
                                if r['state'] == 'FAILS'))
        self.assertEqual(failures, KNOWN_LOAD_FAILURES)

    def test_the_static_and_the_dynamic_agree(self):
        """⚠⚠⚥⚠▣ **⚠ 静态闭包与隔离模拟必须给出同一个答案**。

        ⚠ **⚠ 这两条路互为交叉验证** ⇒ ⇒ **一条错了另一条会响**
        """
        data = AUDIT.audit()
        static = {g['importer'] for g in data['closure_gaps']}
        dynamic = {r['file'] for r in data['load_results']
                   if r['state'] == 'FAILS'}
        # ⚠⚠⚥ **⚠ 静态那类【一定】导致动态失败**（⚠ 动态还可能多出别的
        # ⚠ **⇒ ⇒ 那是【仓内压根没有】的 import ⇒ ⇒ 静态那层看不见 ⇒ ⇒ 用 ⊆ 而非 ＝**
        self.assertTrue(static <= dynamic,
                        '⚠⚠⚥ **静态报的缺口没在动态里响**（⚠ 两条路不一致）')

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 文件名不是 `*_probe.py` ⇒ ⇒ 不改探针面**。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_the_wave_is_registered_in_the_plan_and_agents(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没人找得到它）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        self.assertTrue(plan.is_file())
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('### 5.125', text)
        self.assertIn('release_closure_audit', text)
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            atext = fh.read()
        # W-E3（2026-12-10）：锚点存在性改读演变史索引（AGENTS.md 回归纯契约本体）
        index = ROOT / '.omo' / 'plans' / 'evolution-index.md'
        with io.open(index, encoding='utf-8') as fh:
            etext = fh.read()
        self.assertIn('§5.125', etext)
        self.assertIn('tests/test_release_closure_audit.py', atext)
        self.assertIn('tests.test_release_closure_audit', atext)


if __name__ == '__main__':
    unittest.main()
