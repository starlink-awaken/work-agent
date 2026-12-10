"""**部署态快照审计的合同测试**（§5.122）。

⚠⚠⚥⚠▣ **这一波问的是「仓里判据全绿 ⇒ 实际在跑的那棵树也干净吗」** ——

⚠ `scripts/deploy_tree_audit.py` 审的是**仓外**那份部署态快照
⚠ **⇒ ⇒ 而它正是 launchd 正在定期执行的那份**
⚠ **⇒ ⇒ 而仓里的判据一眼都不看它**（⚠ 推广规则第三百零七版的另一半）

⇒ ⇒ **本文件是 CI 上的真闸**（⚠ 仓内纪律：只产读数、不判红 ⇒ ⇒ 判红的是合同测试）。

⚠⚠⚥ **本文件要盯住的八条纪律** ——

① **快照目录名就是 commit**（⚠ 目录名不是 sha ⇒ ⇒ **不可判**，⚠ 不是「落后 0 个」）；
② **「仓里已修好 · 快照里没修」才是分叉**（⚠ 抄得旧 ≠ 分叉）；
③ **两侧要用【同一个】形状口径**（⚠ 仓内 `_bounded` 自管超时的实现是【合法豁免】）；
④ **不可判不许折成 0 / False**（⚠ 读不懂 ≠ 零处；⚠ 没有活的快照 ≠ 没有禁形）；
⑤ **入口必须从 launchd 注册里解析**（⚠ 不许硬编码文件名）；
⑥ **注册读不出来 ⇒ 不可判**（⚠ 不是「没人指向它」）；
⑦ **一跳可达是【静态口径】**（⚠ 偏保守 ⇒ ⇒ 不会把「不活跃」说成假话）；
⑧ **判据只读**（⚠ 不写任何文件、不重建快照、不改注册）。

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带 git 仓 ＋ 夹具快照 ＋ 夹具 plist
⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**。
"""
from __future__ import annotations

import ast
import importlib.util
import io
import os
import plistlib
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'deploy_tree_audit.py'

# ⚠⚠⚥⚠▣ **⚠ 子进程一律走共享实现**（§5.115）——
# ⚠ **`subprocess.run(timeout=)` 是 POSIX 陷阱形状**：⚠ 超时后调 `process.wait()`
# ⚠ （无限等）⇒ ⇒ **父进程跟着一起挂死** ⇒ ⇒ **⚠ 连夹具里也不许用**
sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('deploy_tree_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


# ══════════════════════════════════════════════════════════════
#  夹具源码
# ══════════════════════════════════════════════════════════════

#: ⚠ **⚠ 快照里那份「老的」health.py** —— ⚠ 有 POSIX 陷阱
OLD_HEALTH = '''#!/usr/bin/env python3
import subprocess


def probe():
    pmset = subprocess.run(['/usr/bin/pmset', '-g', 'custom'], check=False,
                           capture_output=True, text=True, timeout=10)
    return pmset.stdout
'''

#: ⚠ **⚠ 仓里那份「修好的」health.py** —— ⚠ 自管超时（⚠ 合法豁免）
FIXED_HEALTH = '''#!/usr/bin/env python3
import subprocess
import time


def _run_bounded(argv, timeout):
    try:
        proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE)
    except Exception:
        return None, None
    deadline = time.time() + timeout
    while True:
        try:
            wait = max(0.0005, min(0.2, deadline - time.time()))
            return proc.communicate(timeout=wait)
        except subprocess.TimeoutExpired:
            if time.time() >= deadline:
                try:
                    proc.kill()
                except Exception:
                    pass
                return None, None


def probe():
    out, _err = _run_bounded(['/usr/bin/pmset', '-g', 'custom'], 10)
    return out
'''

#: ⚠ **⚠ 两侧【完全一样】的无界等待**（⚠ ⇒ ⇒ **不是分叉**）
AGENT_SUPPORT = '''#!/usr/bin/env python3
import subprocess


def a():
    return subprocess.run(['true'])


def b():
    return subprocess.run(['true'])


def c():
    return subprocess.run(['true'])


def d():
    return subprocess.run(['true'])
'''

#: ⚠ **⚠ 快照里那份 `agent_support.py`**（⚠ **内容与仓内不同** ⇒ ⚠ 「抄得旧」
#: ⇒ ⇒ ⚠ **但形状一模一样** ⇒ ⇒ **所以它【不是分叉】**）
AGENT_SUPPORT_OLD = '''#!/usr/bin/env python3
import subprocess


def d():
    return subprocess.run(['true'])


def c():
    return subprocess.run(['true'])


def b():
    return subprocess.run(['true'])


def a():
    return subprocess.run(['true'])
'''

#: ⚠ **⚠ 入口脚本**（⚠ 不提任何快照内文件 ⇒ ⇒ 「不活跃」在一跳口径下成立）
ENTRY_SCRIPT = '''#!/bin/bash
set -euo pipefail
rsync -a --ignore-existing source:/dest/ "$HOME/Backups/x"
'''

#: ⚠ **⚠ 入口脚本（提到 health.py）**（⚠ ⇒ ⇒ 一跳可达）
ENTRY_REACHES = '''#!/bin/bash
set -euo pipefail
python3 health.py
'''


def _git(repo, *args):
    res = _br.run_compat(['git', '-C', str(repo)] + list(args),
                         capture_output=True, text=True, check=False, timeout=60)
    return res


def _commit(repo, message):
    _git(repo, 'add', '-A')
    _git(repo, '-c', 'user.email=fixture@example.com',
         '-c', 'user.name=Fixture', 'commit', '-m', message)


class Fixture(object):
    """⚠ **⚠ 一个完整的夹具**（⚠ 仓 ＋ 快照 ＋ 注册）—— ⚠ 全部自带。"""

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
        self._write_repo_files()
        _commit(self.repo, 'first')
        self.first_sha = _git(self.repo, 'rev-parse', 'HEAD').stdout.strip()

        # ⚠ **⚠ 再来一个提交** ⇒ ⇒ 快照落后 1 个提交
        (self.repo / 'README.md').write_text('second\n', encoding='utf-8')
        _commit(self.repo, 'second')
        self.head_sha = _git(self.repo, 'rev-parse', 'HEAD').stdout.strip()

        # ⚠ **⚠ 快照目录名 = 第一个 commit 的 sha**（⚠ 这就是「快照 ↔ commit」的对应）
        self.snap_name = self.first_sha[:12]
        self.snap = self.releases / self.snap_name
        (self.snap / 'ops' / 'studio').mkdir(parents=True)
        (self.snap / 'ops' / 'studio' / 'health.py').write_text(
            OLD_HEALTH, encoding='utf-8')
        (self.snap / 'ops' / 'studio' / 'agent_support.py').write_text(
            AGENT_SUPPORT_OLD, encoding='utf-8')
        (self.snap / 'ops' / 'studio' / 'pull-backups.sh').write_text(
            ENTRY_SCRIPT, encoding='utf-8')

    def _write_repo_files(self):
        studio = self.repo / 'ops' / 'studio'
        studio.mkdir(parents=True)
        (studio / 'health.py').write_text(FIXED_HEALTH, encoding='utf-8')
        (studio / 'agent_support.py').write_text(AGENT_SUPPORT, encoding='utf-8')
        # ⚠ **⚠ 入口脚本仓内也有**（⚠ 与快照一致）⇒ ⇒ 「仓内已无」那个计数才有确切值
        (studio / 'pull-backups.sh').write_text(ENTRY_SCRIPT, encoding='utf-8')

    def write_plist(self, name, program_args, label=None):
        """⇒ 写一个**真的** plist（⚠ 用 plistlib 写 ⇒ ⇒ 解析器一定认）。"""
        payload = {'Label': label or name}
        payload['ProgramArguments'] = list(program_args)
        path = self.launchagents / ('%s.plist' % name)
        with open(path, 'wb') as fh:
            plistlib.dump(payload, fh)
        return path

    def write_broken_plist(self, name):
        """⇒ 写一个**读不出来**的 plist（⚠ ⇒ ⇒ 「不可判」的夹具）。"""
        path = self.launchagents / ('%s.plist' % name)
        with open(path, 'wb') as fh:
            fh.write(b'<<< this is not a plist >>>\x00\x01')
        return path

    def point_at(self, name, entry_rel='ops/studio/pull-backups.sh',
                 label=None):
        """⇒ 注册指向快照里的某个入口文件。"""
        target = self.snap / entry_rel
        return self.write_plist(name, ['/bin/bash', str(target)],
                                label=label)

    def audit(self, **kwargs):
        params = {'root': str(self.repo),
                  'releases_root': str(self.releases.resolve()),
                  'launchagents_dir': str(self.launchagents.resolve())}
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
#  ① 快照发现 ＋ commit 对应
# ══════════════════════════════════════════════════════════════

class TestSnapshotDiscovery(unittest.TestCase):
    """⚠ **快照怎么被找到、commit 怎么被对上**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_snapshot_is_discovered_not_hardcoded(self):
        data = self.fx.audit()
        self.assertEqual(len(data['snapshots']), 1)
        self.assertEqual(data['snapshots'][0]['name'], self.fx.snap_name)

    def test_dir_name_is_matched_to_a_commit_in_the_repo(self):
        data = self.fx.audit()
        snap = data['snapshots'][0]
        self.assertEqual(snap['commit'], self.fx.snap_name)
        self.assertIs(snap['commit_in_this_repo'], True)

    def test_commits_behind_head_is_counted(self):
        data = self.fx.audit()
        snap = data['snapshots'][0]
        self.assertEqual(snap['commits_behind_head'], 1)
        self.assertEqual(data['summary']['max_commits_behind'], 1)

    def test_non_sha_dir_name_is_undetermined_not_zero(self):
        """⚠⚠⚥ **⚠ 目录名不是 sha ⇒ ⇒ 不可判，⚠ 不是「落后 0 个」**。"""
        latest = self.fx.releases / 'latest'
        latest.mkdir()
        data = self.fx.audit()
        names = {s['name']: s for s in data['snapshots']}
        self.assertIn('latest', names)
        self.assertIsNone(names['latest']['commit'])
        self.assertIsNone(names['latest']['commits_behind_head'])
        self.assertIsNone(names['latest']['commit_in_this_repo'])

    def test_commit_absent_from_repo_is_undetermined_not_zero(self):
        """⚠⚠⚥ **⚠ 目录名是 sha 但本仓解析不了 ⇒ ⇒ 不可判，⚠ 不是「落后 0 个」**。"""
        orphan = self.fx.releases / 'deadbeefff00d'
        orphan.mkdir()
        data = self.fx.audit()
        names = {s['name']: s for s in data['snapshots']}
        self.assertIn('deadbeefff00d', names)
        self.assertIs(names['deadbeefff00d']['commit_in_this_repo'], False)
        self.assertIsNone(names['deadbeefff00d']['commits_behind_head'])

    def test_max_behind_is_none_when_nothing_is_determinable(self):
        """⚠⚠⚥ **⚠ 全不可判 ⇒ ⇒ `None`，⚠ 不是 0**（⚠ `0` ＝ 「没落后」⇒ ⇒ 假绿）。

        ⚠ **⚠ 原来的写法是 `max([... or 0 ...] or [0])` ⇒ ⇒ 全部不可判时会给 `0`**
        """
        only_orphan = self.fx.base / 'orphan-only'
        only_orphan.mkdir()
        (only_orphan / 'deadbeefff00d').mkdir()
        data = self.fx.audit(releases_root=str(only_orphan))
        self.assertEqual(data['summary']['snapshots'], 1)
        self.assertIsNone(data['summary']['max_commits_behind'])
        self.assertEqual(data['summary']['snapshots_behind_head'], 0)

    def test_missing_releases_root_is_reported_as_absent(self):
        """⚠⚠⚥ **⚠ 快照根不存在 ⇒ ⇒ 「不可判」，⚠ 不是「零处禁形」**。"""
        data = self.fx.audit(releases_root=str(self.fx.base / 'nope'))
        self.assertIs(data['summary']['releases_present'], False)
        self.assertEqual(data['summary']['snapshots'], 0)
        # ⚠⚠⚥ **⚠ 没有活的快照 ⇒ 「有没有禁形」是【不可判】⇒ ⇒ 不是 False**
        self.assertIsNone(data['summary']['live_tree_has_repo_banned_shapes'])

    def test_empty_releases_root_is_also_undetermined_for_the_tree(self):
        """⚠⚠⚥ **⚠ 根在但一个快照都没有 ⇒ ⇒ 同样是不可判**。"""
        empty = self.fx.base / 'empty'
        empty.mkdir()
        data = self.fx.audit(releases_root=str(empty))
        self.assertIs(data['summary']['releases_present'], True)
        self.assertEqual(data['summary']['snapshots'], 0)
        self.assertIsNone(data['summary']['live_tree_has_repo_banned_shapes'])
        self.assertIsNone(data['summary']['banned_shapes_reachable_in_one_hop'])


# ══════════════════════════════════════════════════════════════
#  ② 逐文件差异
# ══════════════════════════════════════════════════════════════

class TestFileDiff(unittest.TestCase):
    """⚠ **快照与仓内同名文件的差异**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def _files(self, data):
        snap = data['snapshots'][0]
        return {f['path']: f for f in snap['files']}

    def test_same_content_is_same(self):
        """⚠ **⚠ 两侧一模一样 ⇒ ⇒ SAME**（⚠ `pull-backups.sh` 就是这样）。"""
        data = self.fx.audit()
        entry = self._files(data)['ops/studio/pull-backups.sh']
        self.assertEqual(entry['status'], 'SAME')
        self.assertEqual(entry['snapshot_sha256'], entry['repo_sha256'])

    def test_changed_content_is_different(self):
        data = self.fx.audit()
        entry = self._files(data)['ops/studio/health.py']
        self.assertEqual(entry['status'], 'DIFFERENT')
        self.assertNotEqual(entry['snapshot_sha256'], entry['repo_sha256'])

    def test_file_absent_in_repo_is_counted_separately(self):
        """⚠⚠⚥ **⚠ 仓里没有这个文件 ⇒ ⇒ ABSENT_IN_REPO（⚠ 不是「相同」）**。"""
        (self.fx.snap / 'ops' / 'studio' / 'extra.py').write_text(
            'x = 1\n', encoding='utf-8')
        data = self.fx.audit()
        entry = self._files(data)['ops/studio/extra.py']
        self.assertEqual(entry['status'], 'ABSENT_IN_REPO')
        self.assertEqual(data['snapshots'][0]['files_absent_in_repo'], 1)

    def test_summary_counts_different_files(self):
        data = self.fx.audit()
        # ⚠ **⚠ 两个不同**：⚠ `health.py`（形状分叉）＋ `agent_support.py`（形状相同）
        self.assertEqual(data['summary']['files_different_total'], 2)


# ══════════════════════════════════════════════════════════════
#  ③ 形状判定（⚠ 必须与仓内口径一致）
# ══════════════════════════════════════════════════════════════

class TestShapeJudgement(unittest.TestCase):
    """⚠ **⚠ 判据用的是仓内【真实口径】，⚠ 不是「看起来像」**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_posix_trap_in_snapshot_is_found(self):
        data = self.fx.audit()
        snap = data['snapshots'][0]
        self.assertEqual(snap['trap_sites_total'], 1)
        self.assertEqual(snap['unbounded_sites_total'], 4)
        self.assertEqual(data['summary']['trap_sites_in_deployment_tree'], 1)

    def test_the_two_hang_shapes_are_counted_separately(self):
        """⚠⚠⚥ **⚠ 「一个数好几个口径 ⇒ 它不是数」⇒ ⇒ 两类挂死必须分开**。"""
        data = self.fx.audit()
        s = data['summary']
        self.assertEqual(s['trap_sites_in_deployment_tree'], 1)
        self.assertEqual(s['unbounded_sites_in_deployment_tree'], 4)

    def test_bounded_self_managed_impl_is_not_a_trap(self):
        """⚠⚠⚥⚠▣ **⚠ 这条是本波最容易踩的坑** ——

        ⚠ **仓内 `ops/studio/health.py` 的 `_run_bounded` 是【合法豁免】**
        ⚠ **⇒ ⇒ 判据若用「粗口径」⇒ ⇒ 会把【已修好的仓内文件】也报成禁形**
        ⚠ **⇒ ⇒ 那就是【假红】，⚠ 而假红优先堵**
        """
        state, sites = AUDIT.trap_sites_of(self.fx.repo / 'ops/studio/health.py')
        self.assertEqual(state, 'READ')
        self.assertEqual(sites, [])

    def test_unreadable_file_is_undetermined_not_zero(self):
        """⚠⚠⚥ **⚠ 语法错 ⇒ ⇒ 不可判，⚠ 不是「零处」**。"""
        broken = self.fx.snap / 'ops' / 'studio' / 'broken.py'
        broken.write_text('def (:\n', encoding='utf-8')
        data = self.fx.audit()
        snap = data['snapshots'][0]
        self.assertEqual(snap['trap_state_undetermined'], 1)
        self.assertEqual(data['summary']['trap_state_undetermined'], 1)

    def test_missing_counterpart_is_absent_not_read_empty(self):
        """⚠⚠⚥ **⚠ 仓内那份不存在 ⇒ ⇒ ABSENT，⚠ 不是「读过了·零处」**。"""
        orphan = self.fx.snap / 'ops' / 'studio' / 'orphan.py'
        orphan.write_text('x = 1\n', encoding='utf-8')
        state, sites = AUDIT.trap_sites_of(self.fx.repo / 'ops/studio/orphan.py')
        self.assertEqual(state, 'ABSENT')
        self.assertEqual(sites, [])

    def test_judgement_is_reused_from_the_repo_contract(self):
        """⚠⚠⚥⚠▣ **⚠ 「唯一实现不许复制」** —— ⚠ 判据必须【引】仓内那份。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) \
                    and node.module == 'test_bounded_subprocess_contract':
                imported.update(alias.name for alias in node.names)
        self.assertIn('_run_call_sites', imported)
        self.assertIn('_communicate_timeout_outside_bounded', imported)


# ══════════════════════════════════════════════════════════════
#  ④ 分叉（⚠ 「仓里已修好 · 快照里没修」）
# ══════════════════════════════════════════════════════════════

class TestDivergence(unittest.TestCase):
    """⚠⚠⚥ **⚠ 抄得旧 ≠ 分叉** —— ⚠ 分叉是【同一种形状，仓里已经没有了】。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def _entry(self, data, rel):
        snap = data['snapshots'][0]
        for f in snap['files']:
            if f['path'] == rel:
                return f
        return None

    def test_fixed_in_repo_but_not_in_snapshot_is_divergence(self):
        data = self.fx.audit()
        entry = self._entry(data, 'ops/studio/health.py')
        self.assertIs(entry['trap_divergence'], True)
        self.assertEqual(entry['trap_divergence_shapes'],
                         ['subprocess.run(timeout=)'])
        self.assertEqual(data['snapshots'][0]['trap_divergence_files'],
                         ['ops/studio/health.py'])

    def test_same_shape_on_both_sides_is_not_divergence(self):
        """⚠⚠⚥ **⚠ 抄得旧 ≠ 分叉** ——
        ⚠ **⚠ 夹具里 `agent_support.py` 内容不同（⚠ 顺序换了），⚠ 但形状一模一样**
        ⇒ ⇒ **那只是「都还欠着」，⚠ 不是「仓里已修好」**
        """
        data = self.fx.audit()
        entry = self._entry(data, 'ops/studio/agent_support.py')
        self.assertEqual(entry['status'], 'DIFFERENT')
        self.assertEqual(len(entry['snapshot_trap_sites']), 4)
        self.assertEqual(len(entry['repo_trap_sites']), 4)
        self.assertIs(entry['trap_divergence'], False)
        self.assertEqual(data['snapshots'][0]['trap_divergence_files'],
                         ['ops/studio/health.py'])

    def test_undetermined_repo_side_is_not_divergence(self):
        """⚠⚠⚥ **⚠ 仓内那份读不出来 ⇒ ⇒ 不可判，⚠ 不许判「已分叉」**。"""
        (self.fx.repo / 'ops' / 'studio' / 'health.py').write_text(
            'def (:\n', encoding='utf-8')
        data = self.fx.audit()
        entry = self._entry(data, 'ops/studio/health.py')
        self.assertIs(entry['trap_divergence'], False)
        self.assertIs(entry['trap_divergence_undetermined'], True)

    def test_summary_lists_divergence_files(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['trap_divergence_files'],
                         ['ops/studio/health.py'])
        self.assertEqual(data['summary']['trap_divergence_undetermined'], 0)


# ══════════════════════════════════════════════════════════════
#  ⑤ launchd 指向 ＋ 入口解析
# ══════════════════════════════════════════════════════════════

class TestLaunchdWiring(unittest.TestCase):
    """⚠ **⚠ 谁在跑它、入口是哪个** —— ⚠ 入口必须【从注册里解析】。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_no_registration_means_no_live_snapshot(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['live_snapshots'], 0)
        self.assertIs(data['snapshots'][0]['is_live'], False)

    def test_registration_makes_the_snapshot_live(self):
        self.fx.point_at('com.example.backup')
        data = self.fx.audit()
        self.assertEqual(data['summary']['live_snapshots'], 1)
        self.assertIs(data['snapshots'][0]['is_live'], True)
        jobs = [j['job'] for j in data['snapshots'][0]['referenced_by_jobs']]
        self.assertEqual(jobs, ['com.example.backup'])

    def test_entry_is_parsed_from_the_registration_not_hardcoded(self):
        """⚠⚠⚥⚠▣ **⚠ 这条钉死「不许硬编码入口」** ——

        ⚠ **⚠ 夹具故意用一个【和真机完全不同的入口名】**
        ⚠ **⇒ ⇒ 判据若写死 `pull-backups.sh` ⇒ ⇒ 这条必红**
        """
        other = self.fx.snap / 'ops' / 'studio' / 'totally-other-entry.sh'
        other.write_text('#!/bin/bash\necho hi\n', encoding='utf-8')
        self.fx.point_at('com.example.other',
                         entry_rel='ops/studio/totally-other-entry.sh')
        data = self.fx.audit()
        entries = data['snapshots'][0]['entry_files']
        self.assertEqual(len(entries), 1)
        self.assertTrue(entries[0].endswith('totally-other-entry.sh'), entries)

    def test_unparseable_registration_is_undetermined(self):
        """⚠⚠⚥ **⚠ 注册读不出来 ⇒ ⇒ 不可判，⚠ 不是「没人指向它」**。"""
        self.fx.write_broken_plist('com.example.broken')
        data = self.fx.audit()
        self.assertEqual(data['summary']['live_snapshots'], 0)
        self.assertIs(data['summary']['entry_resolution_undetermined'], None)

    def test_registration_without_a_snapshot_argument_is_undetermined(self):
        """⚠⚠⚥ **⚠ 注册【提到了】快照根但程序参数里没有 ⇒ ⇒ 指向方式不明**。"""
        path = self.fx.launchagents / 'com.example.odd.plist'
        path.write_text(
            '<plist><dict><key>WorkingDirectory</key>'
            '<string>%s</string></dict></plist>' % self.fx.releases.resolve(),
            encoding='utf-8')
        data = self.fx.audit()
        self.assertEqual(data['summary']['live_snapshots'], 0)
        self.assertEqual(len(data['launchd_jobs']), 1)
        self.assertIsNone(data['launchd_jobs'][0]['snapshot'])
        self.assertEqual(data['launchd_jobs'][0]['reference_kind'],
                         'NON_ARGUMENT')


# ══════════════════════════════════════════════════════════════
#  ⑥ 一跳可达（⚠ 静态口径）
# ══════════════════════════════════════════════════════════════

class TestOneHopReachability(unittest.TestCase):
    """⚠ **⚠ 禁形在不在被执行的路径上**（⚠ 危害要单独验）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_entry_not_referencing_the_trap_file_means_not_reachable(self):
        self.fx.point_at('com.example.backup')
        data = self.fx.audit()
        snap = data['snapshots'][0]
        self.assertEqual(snap['reachable_in_one_hop'], [])
        self.assertEqual(snap['trap_files_reachable_in_one_hop'], [])
        self.assertIs(data['summary']['banned_shapes_reachable_in_one_hop'],
                      False)

    def test_entry_referencing_the_trap_file_means_reachable(self):
        """⚠⚠⚥ **⚠ 一旦入口提到它 ⇒ ⇒ 「不活跃」就站不住** —— ⚠ 这正是那个洞。"""
        (self.fx.snap / 'ops' / 'studio' / 'pull-backups.sh').write_text(
            ENTRY_REACHES, encoding='utf-8')
        self.fx.point_at('com.example.backup')
        data = self.fx.audit()
        snap = data['snapshots'][0]
        self.assertIn('health.py', snap['reachable_in_one_hop'])
        self.assertEqual(snap['trap_files_reachable_in_one_hop'],
                         ['health.py'])
        self.assertIs(data['summary']['banned_shapes_reachable_in_one_hop'],
                      True)

    def test_name_boundary_does_not_match_a_longer_name(self):
        """⚠⚠⚥ **⚠ `health.py` 不许被 `health.pyc` 误命中**。"""
        (self.fx.snap / 'ops' / 'studio' / 'health.pyc').write_text(
            'x\n', encoding='utf-8')
        (self.fx.snap / 'ops' / 'studio' / 'pull-backups.sh').write_text(
            ENTRY_REACHES, encoding='utf-8')
        self.fx.point_at('com.example.backup')
        data = self.fx.audit()
        snap = data['snapshots'][0]
        self.assertIn('health.py', snap['reachable_in_one_hop'])
        self.assertNotIn('health.pyc', snap['reachable_in_one_hop'])


# ══════════════════════════════════════════════════════════════
#  ⑦ 纪律（⚠ 只读 · 不判红 · 不复制实现）
# ══════════════════════════════════════════════════════════════

class TestDiscipline(unittest.TestCase):
    """⚠ **⚠ 判据本身的纪律**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_audit_writes_nothing(self):
        """⚠⚠⚥⚠▣ **⚠ 只读**（⚠ 不重建快照、不改注册、不写任何文件）。"""
        self.fx.point_at('com.example.backup')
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
        import json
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
        self.assertEqual(data['audit'], 'deploy_tree_audit')
        self.assertIn('provenance', data)
        self.assertIn('measured_from', data['provenance'])
        self.assertIn('machine_id', data['provenance'])

    def test_render_does_not_crash_on_an_empty_tree(self):
        data = self.fx.audit(releases_root=str(self.fx.base / 'nope'))
        text = AUDIT.render(data)
        self.assertIn('不可判', text)


# ══════════════════════════════════════════════════════════════
#  ⑧ 真仓断言（⚠ 那才是 CI 上的真闸）
# ══════════════════════════════════════════════════════════════

class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。
    """

    def test_the_repo_side_health_py_is_clean(self):
        """⚠⚠⚥⚠▣ **⚠ 「仓里已修好」这一半必须是真的**（⚠ §5.119 ⑥ 修的正是它）。"""
        state, sites = AUDIT.trap_sites_of(ROOT / 'ops' / 'studio' / 'health.py')
        self.assertEqual(state, 'READ')
        self.assertEqual(sites, [])

    def test_the_repo_side_health_py_owns_its_timeout(self):
        """⚠⚠⚥ **⚠ 它是【自管超时】⇒ ⇒ 所以「仓里干净」不是因为它没跑子进程**。

        ⚠⚠⚥⚠▣ **⚠ 必须用 AST 判「没有 `subprocess.run(`」** ——
        ⚠ **⚠ 那个文件里【注释和 docstring 里都写着 `subprocess.run(..., timeout=)`】**
        ⚠ **⇒ ⇒ 文本扫会【假红】**（⚠ §5.65 的坑：⚠ 提一句不算）
        """
        path = ROOT / 'ops' / 'studio' / 'health.py'
        with io.open(path, encoding='utf-8') as fh:
            src = fh.read()
        self.assertIn('def _run_bounded(', src)
        tree = ast.parse(src)
        calls = [node.lineno for node in ast.walk(tree)
                 if isinstance(node, ast.Attribute)
                 and node.attr in ('run', 'check_output', 'check_call')
                 and isinstance(node.value, ast.Name)
                 and node.value.id == 'subprocess']
        self.assertEqual(calls, [])

    def test_the_repo_side_still_owes_the_unbounded_waits(self):
        """⚠⚠⚥ **⚠ 仓内那份 `agent_support.py` 仍欠着 4 处无界等待** ——
        ⚠ **⇒ ⇒ 快照里那 4 处【不是分叉】，⚠ 只是【都还欠着】**。"""
        state, sites = AUDIT.trap_sites_of(
            ROOT / 'ops' / 'studio' / 'agent_support.py')
        self.assertEqual(state, 'READ')
        self.assertEqual(len(sites), 4)
        self.assertTrue(all(not s['posix_trap'] for s in sites))

    def test_this_wave_is_wired_into_ci_and_the_mutation_harness(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波的两道接线** —— ⚠ 断了任何一道，⚠ 这一波就是装饰。

        ⚠ **① CI 真的跑这条合同测试**（⚠ 不然本地绿 ＋ CI 不跑 ＝ 假绿）
        ⚠ **② 尺子挂在正确的文件上**（⚠ 不然那一层量不到东西）
        """
        ci = ROOT / '.github' / 'workflows' / 'project-check.yml'
        self.assertTrue(ci.is_file())
        self.assertTrue(SCRIPT.is_file())
        with io.open(ci, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn('test_deploy_tree_audit.py', text)
        harness = ROOT / 'scripts' / 'mutation_harness.py'
        with io.open(harness, encoding='utf-8') as fh:
            htext = fh.read()
        self.assertIn("'s5122': ['tests.test_deploy_tree_audit']", htext)
        self.assertIn("'s5122': 'scripts/deploy_tree_audit.py'", htext)

    def test_the_wave_is_registered_in_the_plan_and_agents(self):
        """⚠⚠⚥⚠▣ **⚠ 这一波必须被【登记】** —— ⚠ 判据不在文档里 ＝ 没人找得到它。

        ⚠ **⚠ 登记有两处**（⚠ 方案小节 ＋ `AGENTS.md` 的契约表）⇒ ⇒ **两处都要在**
        """
        plan = ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'
        self.assertTrue(plan.is_file())
        with io.open(plan, encoding='utf-8') as fh:
            text = fh.read()
        # ⚠ **⚠ 方案里的小节号写的是 `### 5.122`（⚠ 无 `§` 前缀）**
        self.assertIn('### 5.122', text)
        self.assertIn('deploy_tree_audit', text)
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            atext = fh.read()
        # W-E3（2026-12-10）：锚点存在性改读演变史索引（AGENTS.md 回归纯契约本体）
        index = ROOT / '.omo' / 'plans' / 'evolution-index.md'
        with io.open(index, encoding='utf-8') as fh:
            etext = fh.read()
        self.assertIn('§5.122', etext)
        self.assertIn('tests/test_deploy_tree_audit.py', atext)
        self.assertIn('tests.test_deploy_tree_audit', atext)

    def test_the_probe_count_is_unchanged(self):
        """⚠⚠⚥ **⚠ 本波【不新增探针】⇒ ⇒ 探针数仍是 13**。"""
        probes = sorted(p.name for p in (ROOT / 'scripts').glob('*_probe.py'))
        self.assertEqual(len(probes), 13)

    def test_the_audit_script_is_not_a_probe(self):
        """⚠⚠⚥ **⚠ 文件名不是 `*_probe.py` ⇒ ⇒ 不改探针面**。"""
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))


if __name__ == '__main__':
    unittest.main()
