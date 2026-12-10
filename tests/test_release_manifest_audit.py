"""**发布清单 ⇄ 部署态快照 接缝审计的合同测试**（§5.123）。

⚠⚠⚥⚠▣ **这一波问的是「被判过的那份发布，和实际发布出去的那棵树，对得上吗」** ——

⚠ `scripts/release_manifest_audit.py` 审的是**仓里那套「发布要被判过」的保证**
⚠ **和【仓外那棵正在被 launchd 跑的树】之间的接缝**
⚠ **⇒ ⇒ 而 §5.119 已经让清单受管、§5.122 已经看见那棵树，⚠ 两边之间【没有任何一道接缝】**

⇒ ⇒ **本文件是 CI 上的真闸**（⚠ 仓内纪律：只产读数、不判红 ⇒ ⇒ 判红的是合同测试）。

⚠⚠⚥ **本文件要盯住的八条纪律** ——

① **清单不许在本仓复制一份**（⚠ 那份清单会腐 ⇒ ⇒ **必须从发布器里读**）
② **清单与快照的文件集要分三个桶**（⚠ 两边都有 / 只在清单 / 只在快照 ⇒ ⇒ **合成一个差集会把两个问题混成一个**）
③ **正在被 launchd 执行的入口，在不在清单里**（⚠ **最尖锐的一条**）
④ **「它是不是这份清单产出的」要问 git**（⚠ 快照目录名就是 commit）
⑤ **出处证明在不在快照旁边**（⚠ **事后能不能自证**）
⑥ **不可判不许折成 0 / False**（⚠ 目录名不是 sha ⇒ ⇒ 不可判；⚠ 根不存在 ⇒ ⇒ 不可判）
⑦ **判据只读**（⚠ 不写任何文件、不重建发布、不改清单、不改 launchd）
⑧ **清单覆盖入口那条【现在就是红的】⇒ ⇒ 判据不许拿它当门禁**
   （⚠ 改清单 ＝ 改发布链 ⇒ ⇒ **需你点头** ⇒ ⇒ **缺陷登记在 USER-ACTIONS，⚠ 不做成红灯**）

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带 git 仓 ＋ 夹具快照 ＋ 夹具 plist ＋ **注入的清单**
⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**。
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import plistlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'release_manifest_audit.py'

# ⚠⚠⚥⚠▣ **⚠ 子进程一律走共享实现**（§5.115）——
# ⚠ **`subprocess.run(timeout=)` 是 POSIX 陷阱形状**：⚠ 超时后调 `process.wait()`
# ⚠ （无限等）⇒ ⇒ **父进程跟着一起挂死** ⇒ ⇒ **⚠ 连夹具里也不许用**
sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('release_manifest_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


# ══════════════════════════════════════════════════════════════
#  夹具
# ══════════════════════════════════════════════════════════════

#: ⚠ **⚠ 注入的清单**（⚠ 夹具自己定，⚠ 不读真仓）
MANIFEST = (
    'ops/studio/entry.sh',
    'ops/studio/other.py',
    'ops/studio/build-release.py',
)


def _git(repo, *args):
    return _br.run_compat(['git', '-C', str(repo)] + list(args),
                          capture_output=True, text=True, check=False, timeout=60)


def _commit(repo, message):
    _git(repo, 'add', '-A')
    _git(repo, '-c', 'user.email=fixture@example.com',
         '-c', 'user.name=Fixture', 'commit', '-m', message)


class Fixture(object):
    """⚠ **⚠ 一个完整的夹具**（⚠ 仓 ＋ 两份快照 ＋ 两份注册 ＋ 注入清单）。"""

    def __init__(self, base):
        self.base = Path(base)
        self.repo = self.base / 'repo'
        self.releases = self.base / 'releases'
        self.launchagents = self.base / 'LaunchAgents'
        self.repo.mkdir(parents=True)
        self.releases.mkdir(parents=True)
        self.launchagents.mkdir(parents=True)

        # ⚠ **⚠ 夹具自带 git 仓**（⚠ ⚠ **不许依赖本仓的 .git** ——
        # ⚠ ⚠ **变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖本仓 git 的断言会 exit 128）
        _git(self.repo, 'init')

        # ⚠ **⚠ 第一笔 commit：⚠ 【还没有】那个发布器**
        studio = self.repo / 'ops' / 'studio'
        studio.mkdir(parents=True)
        (studio / 'entry.sh').write_text('#!/bin/bash\necho entry\n',
                                         encoding='utf-8')
        (studio / 'other.py').write_text('x = 1\n', encoding='utf-8')
        (studio / 'legacy.sh').write_text('#!/bin/bash\necho legacy\n',
                                          encoding='utf-8')
        _commit(self.repo, 'first')
        self.first_sha = _git(self.repo, 'rev-parse', 'HEAD').stdout.strip()

        # ⚠ **⚠ 第二笔 commit：⚠ 发布器进来了，⚠ `legacy.sh` 被删掉**
        (studio / 'build-release.py').write_text('RELEASE_FILES = ()\n',
                                                  encoding='utf-8')
        (studio / 'legacy.sh').unlink()
        _commit(self.repo, 'second')
        self.second_sha = _git(self.repo, 'rev-parse', 'HEAD').stdout.strip()

        # ⚠ **⚠ 两份快照**（⚠ 目录名 = 那笔 commit）
        self.snap_old = self.releases / self.first_sha[:12]
        (self.snap_old / 'ops' / 'studio').mkdir(parents=True)
        for rel in ('ops/studio/entry.sh', 'ops/studio/other.py',
                    'ops/studio/legacy.sh'):
            (self.snap_old / rel).write_text('old\n', encoding='utf-8')
        self.snap_new = self.releases / self.second_sha[:12]
        (self.snap_new / 'ops' / 'studio').mkdir(parents=True)
        for rel in MANIFEST:
            (self.snap_new / rel).write_text('new\n', encoding='utf-8')

    def write_plist(self, name, target, label=None):
        payload = {'Label': label or name,
                   'ProgramArguments': ['/bin/bash', str(target)]}
        path = self.launchagents / ('%s.plist' % name)
        with open(path, 'wb') as fh:
            plistlib.dump(payload, fh)
        return path

    def audit(self, **kwargs):
        params = {'root': str(self.repo),
                  'releases_root': str(self.releases.resolve()),
                  'launchagents_dir': str(self.launchagents.resolve()),
                  'manifest': MANIFEST}
        params.update(kwargs)
        return AUDIT.audit(**params)

    def snapshot(self, data, name):
        for snap in data['snapshots']:
            if snap['name'] == name:
                return snap
        return None


def tree_state(root):
    """⇒ 目录指纹（⚠ 用来证明「只读」）。"""
    out = {}
    for path in sorted(Path(root).rglob('*')):
        if path.is_file():
            out[path.relative_to(root).as_posix()] = path.stat().st_size
    return out


# ══════════════════════════════════════════════════════════════
#  ① 清单的唯一真源（⚠ 不许复制一份）
# ══════════════════════════════════════════════════════════════

class TestManifestSingleSource(unittest.TestCase):
    """⚠⚠⚥ **⚠ 清单必须【读】出来，⚠ 不是【写】出来**。"""

    def test_the_script_contains_no_manifest_path_literal(self):
        """⚠⚠⚥⚠▣ **⚠ 本仓不许出现任何清单路径的字面量**（⚠ 那份清单会腐）。

        ⚠⚠⚥ **⚠ 用 AST 扫字符串常量** —— ⚠ ⚠ docstring 里提一句不算
        （⚠ §5.65 的坑）⇒ ⇒ **⇒ 只扫模块级的字符串常量赋值**。
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        literals = []
        for node in tree.body:
            if isinstance(node, ast.Assign):
                for value in node.value.elts if isinstance(
                        node.value, (ast.Tuple, ast.List)) else []:
                    if isinstance(value, ast.Constant) and isinstance(
                            value.value, str):
                        literals.append(value.value)
        for literal in literals:
            self.assertFalse(
                literal.startswith(('ops/studio/', 'scripts/', 'config/',
                                    'docs/')),
                '⚠ 清单路径不许硬编码在判据里：%s' % literal)

    def test_the_manifest_is_read_from_the_publisher(self):
        """⚠⚠⚥ **⚠ 唯一真源 ＝ `build-release.py` 的 `RELEASE_FILES`**。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) \
                    and node.module == 'test_bounded_subprocess_contract':
                imported.update(alias.name for alias in node.names)
        self.assertIn('_release_manifest_files', imported)

    def test_the_manifest_reads_the_same_list_as_the_repo_contract(self):
        """⚠⚠⚥ **⚠ 两处读法必须给出同一份清单**（⚠ ⚠ 不许分叉）。"""
        from test_bounded_subprocess_contract import _release_manifest_files
        self.assertEqual(tuple(AUDIT.manifest_files()),
                         tuple(_release_manifest_files()))


# ══════════════════════════════════════════════════════════════
#  ② 文件集对账（⚠ 三个桶）
# ══════════════════════════════════════════════════════════════

class TestFileSetReconciliation(unittest.TestCase):
    """⚠ **⚠ 清单与快照的文件集**（⚠ 两个方向的问题要分开）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_three_buckets_are_reported_separately(self):
        data = self.fx.audit()
        old = self.fx.snapshot(data, self.fx.first_sha[:12])
        self.assertEqual(old['manifest_only'], ['ops/studio/build-release.py'])
        self.assertEqual(old['snapshot_only'], ['ops/studio/legacy.sh'])
        self.assertEqual(sorted(old['in_both']),
                         ['ops/studio/entry.sh', 'ops/studio/other.py'])
        # ⚠⚠⚥ **⚠ 两侧都非空 ⇒ ⇒ 文件集【不等于】清单**（⚠ 这一侧也得钉住）
        self.assertIs(old['file_set_equals_manifest'], False)

    def test_a_matching_snapshot_has_no_manifest_only_and_no_snapshot_only(self):
        data = self.fx.audit()
        new = self.fx.snapshot(data, self.fx.second_sha[:12])
        self.assertEqual(new['manifest_only'], [])
        self.assertEqual(new['snapshot_only'], [])
        self.assertIs(new['file_set_equals_manifest'], True)

    def test_classify_does_not_collapse_to_one_difference(self):
        """⚠⚠⚥ **⚠ 「差集」只有一个方向，⚠ 而这里有两个方向的问题**。"""
        buckets = AUDIT.classify(['a', 'b'], ('b', 'c'))
        self.assertEqual(buckets['in_both'], ['b'])
        self.assertEqual(buckets['manifest_only'], ['c'])
        self.assertEqual(buckets['snapshot_only'], ['a'])


# ══════════════════════════════════════════════════════════════
#  ③ 正在被执行的入口（⚠ 最尖锐的一条）
# ══════════════════════════════════════════════════════════════

class TestScheduledEntryCoverage(unittest.TestCase):
    """⚠ **⚠ 清单覆不覆盖正在被 launchd 跑的那个文件**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_no_registration_means_no_scheduled_entry(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['scheduled_entries_total'], 0)
        self.assertIsNone(data['summary']['manifest_covers_scheduled_entries'])

    def test_a_covered_entry_is_reported_as_covered(self):
        self.fx.write_plist('com.example.covered',
                            self.fx.snap_new / 'ops/studio/entry.sh')
        data = self.fx.audit()
        self.assertEqual(data['summary']['scheduled_entries_total'], 1)
        self.assertIs(data['summary']['manifest_covers_scheduled_entries'],
                      True)
        self.assertEqual(data['summary']['scheduled_entries_missing_from_manifest'],
                         [])

    def test_an_uncovered_entry_is_named(self):
        """⚠⚠⚥⚠▣ **⚠ 这就是本波最尖锐的那条** ——
        ⚠ **⚠ 清单不覆盖正在被跑的那个文件 ⇒ ⇒ 「被判过的那份发布」覆盖不到它**。
        """
        self.fx.write_plist('com.example.uncovered',
                            self.fx.snap_old / 'ops/studio/legacy.sh')
        data = self.fx.audit()
        self.assertIs(data['summary']['manifest_covers_scheduled_entries'],
                      False)
        self.assertEqual(
            data['summary']['scheduled_entries_missing_from_manifest'],
            ['ops/studio/legacy.sh'])
        old = self.fx.snapshot(data, self.fx.first_sha[:12])
        self.assertEqual(old['scheduled_entries_missing_from_manifest'],
                         ['ops/studio/legacy.sh'])

    def test_entry_path_is_relative_to_the_snapshot_root(self):
        """⚠⚠⚥ **⚠ 清单里的路径是相对源码根的 ⇒ ⇒ 必须换算成相对快照根**。"""
        self.fx.write_plist('com.example.covered',
                            self.fx.snap_new / 'ops/studio/entry.sh')
        data = self.fx.audit()
        entry = data['scheduled_entries'][0]
        self.assertEqual(entry['entry'], 'ops/studio/entry.sh')
        self.assertEqual(entry['snapshot'], self.fx.second_sha[:12])

    def test_a_registration_pointing_outside_is_not_counted(self):
        """⚠⚠⚥ **⚠ 指向快照外的注册 ⇒ ⇒ 不是这份发布的入口**。"""
        outside = self.fx.base / 'outside.sh'
        outside.write_text('#!/bin/bash\n', encoding='utf-8')
        self.fx.write_plist('com.example.outside', outside)
        data = self.fx.audit()
        self.assertEqual(data['summary']['scheduled_entries_total'], 0)


# ══════════════════════════════════════════════════════════════
#  ④ 这份快照是不是清单产出的（⚠ 问 git）
# ══════════════════════════════════════════════════════════════

class TestProvenance(unittest.TestCase):
    """⚠ **⚠ 「它是不是这份清单产出的」**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_publisher_absent_at_that_commit_means_it_cannot_be_the_source(self):
        data = self.fx.audit()
        old = self.fx.snapshot(data, self.fx.first_sha[:12])
        self.assertIs(old['builder_existed_at_commit'], False)
        self.assertIs(old['produced_by_current_manifest'], False)

    def test_publisher_present_and_matching_means_produced(self):
        data = self.fx.audit()
        new = self.fx.snapshot(data, self.fx.second_sha[:12])
        self.assertIs(new['builder_existed_at_commit'], True)
        self.assertIs(new['produced_by_current_manifest'], True)
        self.assertEqual(data['summary']['snapshots_produced_by_current_manifest'],
                         [self.fx.second_sha[:12]])

    def test_non_sha_dir_name_is_undetermined(self):
        """⚠⚠⚥ **⚠ 目录名不是 sha ⇒ ⇒ 不可判，⚠ 不是「不是清单产出的」**。"""
        (self.fx.releases / 'latest').mkdir()
        data = self.fx.audit()
        snap = self.fx.snapshot(data, 'latest')
        self.assertIsNone(snap['builder_existed_at_commit'])
        self.assertIsNone(snap['produced_by_current_manifest'])
        self.assertIsNone(snap['commit'])

    def test_evidence_next_to_the_snapshot_makes_it_self_provable(self):
        """⚠⚠⚥ **⚠ 清单写在快照旁边 ⇒ ⇒ 从快照目录里就能自证**。"""
        manifest = self.fx.snap_new / 'reviewed-source-manifest.json'
        manifest.write_text('{}\n', encoding='utf-8')
        data = self.fx.audit()
        new = self.fx.snapshot(data, self.fx.second_sha[:12])
        self.assertIs(new['self_provable'], True)
        self.assertEqual(new['manifest_files_in_snapshot'],
                         ['reviewed-source-manifest.json'])

    def test_staged_manifest_also_counts_as_evidence(self):
        """⚠⚠⚥ **⚠ 发布器把清单写在 `release-staging/`，⚠ 那也算出处证明**。"""
        staging = self.fx.releases.parent / 'release-staging' \
            / self.fx.second_sha[:12]
        staging.mkdir(parents=True)
        (staging / 'reviewed-source-manifest.json').write_text('{}\n',
                                                               encoding='utf-8')
        data = self.fx.audit()
        new = self.fx.snapshot(data, self.fx.second_sha[:12])
        self.assertIs(new['self_provable'], True)
        self.assertIs(new['staged_manifest_present'], True)

    def test_without_evidence_the_snapshot_is_not_self_provable(self):
        data = self.fx.audit()
        new = self.fx.snapshot(data, self.fx.second_sha[:12])
        self.assertIs(new['self_provable'], False)
        self.assertEqual(data['summary']['snapshots_self_provable'], [])


# ══════════════════════════════════════════════════════════════
#  ⑤ 不可判不许折成 0 / False
# ══════════════════════════════════════════════════════════════

class TestUndeterminedNotZero(unittest.TestCase):
    """⚠⚠⚥ **⚠ 读不到 ≠ 没有**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_missing_releases_root_is_reported_as_absent(self):
        data = self.fx.audit(releases_root=str(self.fx.base / 'nope'))
        self.assertIs(data['summary']['releases_present'], False)
        self.assertEqual(data['summary']['snapshots'], 0)
        self.assertIsNone(data['summary']['manifest_covers_scheduled_entries'])

    def test_missing_launchagents_dir_is_reported_as_absent(self):
        data = self.fx.audit(launchagents_dir=str(self.fx.base / 'nope'))
        self.assertIs(data['summary']['launchagents_present'], False)
        self.assertEqual(data['summary']['scheduled_entries_total'], 0)


# ══════════════════════════════════════════════════════════════
#  ⑥ 纪律（⚠ 只读 · 不判红）
# ══════════════════════════════════════════════════════════════

class TestDiscipline(unittest.TestCase):
    """⚠ **⚠ 判据本身的纪律**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_audit_writes_nothing(self):
        """⚠⚠⚥⚠▣ **⚠ 只读**（⚠ 不重建发布、不改清单、不改注册、不写任何文件）。"""
        self.fx.write_plist('com.example.uncovered',
                            self.fx.snap_old / 'ops/studio/legacy.sh')
        before = tree_state(self.fx.base)
        self.fx.audit()
        after = tree_state(self.fx.base)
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

    def test_script_does_not_use_subprocess_run_family(self):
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

    def test_main_returns_zero(self):
        """⚠⚠⚥ **⚠ 只产读数、不判红 ⇒ ⇒ 永远 exit 0**。"""
        self.assertEqual(AUDIT.main(['--releases-root',
                                      str(self.fx.releases.resolve()),
                                      '--launchagents-dir',
                                      str(self.fx.launchagents.resolve())]),
                         0)

    def test_json_output_is_parseable(self):
        """⚠⚠⚥ **⚠ `--json` 的输出必须能被机器读**（⚠ 不许混进度行）。"""
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            AUDIT.main(['--json', '--releases-root',
                        str(self.fx.releases.resolve()),
                        '--launchagents-dir',
                        str(self.fx.launchagents.resolve())])
        finally:
            sys.stdout = old
        data = json.loads(buf.getvalue())
        self.assertEqual(data['audit'], 'release_manifest_audit')
        self.assertIn('measured_from', data['provenance'])
        self.assertIn('machine_id', data['provenance'])

    def test_render_does_not_crash_on_an_empty_tree(self):
        data = self.fx.audit(releases_root=str(self.fx.base / 'nope'))
        text = AUDIT.render(data)
        self.assertIn('不可判', text)


# ══════════════════════════════════════════════════════════════
#  ⑦ 真仓断言（⚠ 那才是 CI 上的真闸）
# ══════════════════════════════════════════════════════════════

class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。
    """

    def test_the_repo_manifest_is_read_from_the_publisher(self):
        """⚠⚠⚥ **⚠ 真仓里也是同一份清单**（⚠ ⇒ ⇒ 判据没有偷偷换源）。"""
        from test_bounded_subprocess_contract import _release_manifest_files
        self.assertEqual(tuple(AUDIT.manifest_files()),
                         tuple(_release_manifest_files()))
        self.assertGreater(len(AUDIT.manifest_files()), 0)

    def test_the_repo_manifest_covers_the_health_file(self):
        """⚠⚠⚥ **⚠ `ops/studio/health.py` 在清单里**（⚠ ⇒ ⇒ #65 重建时它会被带上）。

        ⚠⚠⚥⚠▣ **⚠ 这条【现在就是真的】** —— ⚠ #61 登记的那处禁形就在这个文件里，
        ⚠ 而 §5.119 已经把它修好了 ⇒ ⇒ **重建 ⇒ 那份发布就带着修好的版本**。
        """
        self.assertIn('ops/studio/health.py', AUDIT.manifest_files())

    def test_the_script_reuses_the_deploy_tree_audit(self):
        """⚠⚠⚥ **⚠ 快照发现与 launchd 解析【复用】§5.122 那一份**（⚠ 不复制）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported.add(alias.name)
        self.assertIn('deploy_tree_audit', imported)

    def test_the_wave_is_registered_in_the_plan_and_agents(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】**（⚠ 判据不在文档里 ＝ 没人找得到它）。"""
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        self.assertTrue(plan.is_file())
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('### 5.123', text)
        self.assertIn('release_manifest_audit', text)
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            atext = fh.read()
        # W-E3（2026-12-10）：锚点存在性改读演变史索引（AGENTS.md 回归纯契约本体）
        index = ROOT / '.omo' / 'plans' / 'evolution-index.md'
        with io.open(index, encoding='utf-8') as fh:
            etext = fh.read()
        self.assertIn('§5.123', etext)
        self.assertIn('tests/test_release_manifest_audit.py', atext)
        self.assertIn('tests.test_release_manifest_audit', atext)

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 文件名不是 `*_probe.py` ⇒ ⇒ 不改探针面**。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))


if __name__ == '__main__':
    unittest.main()
