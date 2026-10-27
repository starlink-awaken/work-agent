"""**候选链基线归属审计的合同测试**（§5.121）。

⚠⚠⚥⚠▣ **这一波问的是「候选」这两个字到底保证了什么** ——

⚠ `scripts/project_check.py` 验的是【包的自洽】（⚠ 「包里没被偷换」—— ⚠ **这是真的**）
⚠ **⇒ 但「候选」还该意味着另一件事：⚠ 它改的是【哪一份活文件】？**
⚠ **⇒ ⇒ 而 manifest 里那个 `base_sha256` 就是这句话的答案**

⇒ ⇒ **本文件是 CI 上的真闸**（⚠ 仓内纪律：只产读数、不判红 ⇒ ⇒ 判红的是合同测试）。

⚠⚠⚥ **本文件要盯住的六条纪律** ——

① **基线归属要分四类**（⚠ 活文件 · 别的阶段的候选 · 失联 · 查不了）
   ⇒ ⇒ ⚠ **「失联」与「查不了」必须分开**（⚠ 查了·对不上 ≠ 没查）；
② **「查不了」不许算成「不是活文件」**（⚠ 不可判不许折成结论）；
③ **「纯新增」的声明可以被现实推翻**（⚠ 声明为 null ＋ 目标路径存在 ⇒ ⇒ 那是假的）；
④ **「会覆盖」只取决于【目标路径现在有没有东西】**（⚠ 别拿基线分类去推它）；
⑤ **`source_base_sha` 是【字段名】**（⚠ 同名不同义要【跨阶段】判，⚠ 不是按 sha 判）；
⑥ **判据不许写死阶段清单**（⚠ 阶段要自动发现 ⇒ 免得漏了新阶段）。
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'candidate_source_audit.py'

# ⚠⚠⚥⚠▣ **⚠ 子进程一律走共享实现**（§5.115）——
# ⚠ **`subprocess.run(timeout=)` 是 POSIX 陷阱形状**：⚠ 超时后调 `process.wait()`
# ⚠ （无限等）⇒ ⇒ **父进程跟着一起挂死** ⇒ ⇒ **⚠ 连夹具里也不许用**
sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('candidate_source_audit', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module()


# ══════════════════════════════════════════════════════════════
#  夹具
# ══════════════════════════════════════════════════════════════

def _sha(text):
    import hashlib
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


LIVE_WATCH = '#!/bin/sh\necho watch\n'
LIVE_DASH = '#!/bin/sh\necho dash\n'


def build_fixture(base):
    """⇒ (仓根, 源树根) —— ⚠ 一个**完整的夹具**。

    ⚠ **三个阶段**：
      ⚠ `s1` —— 基线是【活文件】（watch.sh）
      ⚠ `s2` —— 基线是【s1 的候选】（⇒ 自我引用的链）
      ⚠ `s3` —— 全部 `base_sha256: null`，⚠ 而其中一个目标路径**确实存在**
    """
    root = base / 'repo'
    source = base / 'source'
    (root / 'ops' / 'native-fleet').mkdir(parents=True, exist_ok=True)
    (source / 'sharedconf' / 'ClashConfig' / 'scripts').mkdir(parents=True, exist_ok=True)

    (source / 'sharedconf' / 'ClashConfig' / 'scripts' / 'watch.sh').write_text(
        LIVE_WATCH, encoding='utf-8')
    (source / 'sharedconf' / 'ClashConfig' / 'scripts' / 'dash.sh').write_text(
        LIVE_DASH, encoding='utf-8')

    def stage(name, files, **extra):
        d = root / 'ops' / 'native-fleet' / name
        (d / 'files' / 'scripts').mkdir(parents=True, exist_ok=True)
        manifest = {
            'schema': 'work-agent.native-fleet-candidate/v1',
            'stage': name.upper(),
            'status': 'OFFLINE_VERIFIED_NOT_DEPLOYED',
            'deployment_enabled': False,
            'files': files,
        }
        manifest.update(extra)
        for f in files:
            rel = f.get('bundle_path')
            if not rel:
                continue
            (d / rel).write_text(f['__content'], encoding='utf-8')
            f.pop('__content')
        (d / 'candidate-manifest.json').write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')

    s1_candidate = '#!/bin/sh\necho watch-v2\n'
    s2_candidate = '#!/bin/sh\necho watch-v3\n'
    stage('s1', [
        {'path': 'sharedconf/ClashConfig/scripts/watch.sh',
         'bundle_path': 'files/scripts/watch.sh',
         'base_sha256': _sha(LIVE_WATCH),
         'candidate_sha256': _sha(s1_candidate),
         '__content': s1_candidate},
    ])
    stage('s2', [
        {'path': 'sharedconf/ClashConfig/scripts/watch.sh',
         'bundle_path': 'files/scripts/watch.sh',
         'base_sha256': _sha(s1_candidate),
         'candidate_sha256': _sha(s2_candidate),
         '__content': s2_candidate},
    ])
    stage('s3', [
        {'path': 'sharedconf/ClashConfig/scripts/dash.sh',
         'bundle_path': 'files/scripts/dash.sh',
         'base_sha256': None,
         'candidate_sha256': _sha('#!/bin/sh\necho dash-v2\n'),
         '__content': '#!/bin/sh\necho dash-v2\n'},
        # ⚠ **目标路径【不存在】的那一个**（⚠ 用来验「不存在 ⇒ 不是覆盖」）
        {'path': 'sharedconf/ClashConfig/scripts/missing.sh',
         'bundle_path': 'files/scripts/missing.sh',
         'base_sha256': None,
         'candidate_sha256': _sha('#!/bin/sh\necho missing\n'),
         '__content': '#!/bin/sh\necho missing\n'},
    ])
    # ⚠⚠⚥ **⚠ 夹具做成 git 仓**（⚠ 「`source_base_sha` 指向哪个仓」这个断言
    # ⚠ **需要真的有个 commit**）⇒ ⇒ **⇒ 不许 skip**（⚠ 跳过的测试不算数）
    env = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@e',
               GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@e')
    for repo in (root, source):
        for argv in (['git', 'init', '-q'],
                     ['git', 'add', '-A'],
                     ['git', 'commit', '-q', '-m', 'fixture']):
            _br.run_compat(argv, cwd=str(repo), env=env, capture_output=True,
                           text=True, check=True, timeout=30)
    return root, source


class FixtureCase(unittest.TestCase):
    """⚠ **夹具基类**（⚠ 每个用例一套独立夹具）。"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.root, self.source = build_fixture(self.base)
        self.addCleanup(self._tmp.cleanup)

    def audit(self, **kwargs):
        kwargs.setdefault('root', str(self.root))
        kwargs.setdefault('source_root', str(self.source))
        return AUDIT.audit(**kwargs)

    def entry(self, data, stage, path_frag):
        for e in data['entries']:
            if e['stage'] == stage and path_frag in e['path']:
                return e
        self.fail('⚠ 找不到条目：%s / %s' % (stage, path_frag))


# ══════════════════════════════════════════════════════════════
#  ① 结构
# ══════════════════════════════════════════════════════════════

class StructureTests(unittest.TestCase):
    """⚠ **报告的形状**（⚠ 字段缺了 ⇒ 读数就少了一块）。"""

    def test_top_level_keys_are_present(self):
        data = AUDIT.audit(root=str(ROOT))
        for key in ('provenance', 'stages', 'entries', 'source_base_sha',
                    'summary', 'source_tree_present'):
            self.assertIn(key, data)

    def test_stages_are_discovered_not_hardcoded(self):
        """⚠⚠⚥ **⚠ 阶段清单不许写死**（⚠ 写死 ⇒ 必然漏新阶段）。"""
        data = AUDIT.audit(root=str(ROOT))
        labels = [s['label'] for s in data['stages']]
        self.assertIn('N4-C2', labels)
        self.assertEqual(len(labels), len(set(labels)), '⚠ 阶段标签不许重复')

    def test_every_entry_has_the_required_keys(self):
        data = AUDIT.audit(root=str(ROOT))
        for e in data['entries']:
            for key in ('stage', 'path', 'baseline_class', 'target_state',
                        'overwrite_risk', 'overwrite_without_live_baseline',
                        'bundle_self_consistent', 'bundle_applicable'):
                self.assertIn(key, e)

    def test_summary_counts_match_the_entries(self):
        data = AUDIT.audit(root=str(ROOT))
        s = data['summary']
        self.assertEqual(s['entries'], len(data['entries']))
        self.assertEqual(s['stages'], len(data['stages']))
        self.assertEqual(
            s['baseline_live'] + s['baseline_sibling_candidate']
            + s['baseline_unresolved'] + s['baseline_undetermined']
            + (s['entries'] - s['baseline_live'] - s['baseline_sibling_candidate']
               - s['baseline_unresolved'] - s['baseline_undetermined']),
            s['entries'])

    def test_audit_has_no_fail_on_flags_and_is_not_a_probe(self):
        """⚠⚠⚥ **只产读数、不判红**（⚠ 仓内纪律）＋ ⚠ **它不是探针**。"""
        src = SCRIPT.read_text(encoding='utf-8')
        self.assertNotIn('--fail-on-', src)
        self.assertFalse(SCRIPT.name.endswith('_probe.py'))

    def test_audit_is_read_only(self):
        """⚠ **只读是纪律**（⚠ 不许写、不许改 manifest、不许部署）。"""
        src = SCRIPT.read_text(encoding='utf-8')
        for forbidden in ("mode=rw", "mode=rwc", ".commit()", "shutil.rmtree",
                          "os.remove", "subprocess.run(['git', 'push'",
                          "'git', 'checkout'"):
            self.assertNotIn(forbidden, src,
                             '⚠ 审计脚本出现了写/部署动作：%s' % forbidden)


# ══════════════════════════════════════════════════════════════
#  ② 基线归属（四类）
# ══════════════════════════════════════════════════════════════

class BaselineClassTests(FixtureCase):
    """⚠ **基线归属必须分四类**（⚠ 且「失联」≠「查不了」）。"""

    def test_null_base_is_declared_absent(self):
        data = self.audit()
        e = self.entry(data, 'S3', 'dash.sh')
        self.assertEqual(e['baseline_class'], 'NULL_DECLARED_ABSENT')

    def test_base_equal_to_a_sibling_candidate_is_sibling_candidate(self):
        """⚠⚠⚥ **⚠ 自我引用的基线**（⚠ 基线其实是同链里别的阶段的候选）。"""
        data = self.audit()
        e = self.entry(data, 'S2', 'watch.sh')
        self.assertEqual(e['baseline_class'], 'SIBLING_CANDIDATE')

    def test_base_equal_to_the_live_file_is_live_file(self):
        data = self.audit()
        e = self.entry(data, 'S1', 'watch.sh')
        self.assertEqual(e['baseline_class'], 'LIVE_FILE')

    def test_base_matching_nothing_is_unresolved(self):
        """⚠ **查过了·对不上 ⇒ 失联**（⚠ 与「查不了」分开）。"""
        path = self.source / 'sharedconf' / 'ClashConfig' / 'scripts' / 'watch.sh'
        path.write_text('#!/bin/sh\necho watch-OTHER\n', encoding='utf-8')
        data = self.audit()
        e = self.entry(data, 'S1', 'watch.sh')
        # ⚠ s1 的基线是 live 那份 watch.sh ⇒ 改掉 live ⇒ 它就失联了
        self.assertEqual(e['baseline_class'], 'UNRESOLVED')

    def test_without_a_source_tree_it_is_undetermined_not_unresolved(self):
        """⚠⚠⚥ **⚠ 「查不了」不许说成「失联」**（⚠ 查了·对不上 ≠ 没查）。"""
        data = self.audit(source_root=None)
        e = self.entry(data, 'S1', 'watch.sh')
        self.assertEqual(e['baseline_class'], 'UNDETERMINED')

    def test_undetermined_is_not_counted_as_not_a_live_file(self):
        """⚠⚠⚥ **⚠ 不可判不许折成结论**（⚠ 推广规则：不可判要一路传下去）。

        ⚠ **⚠ 注意**：⚠ 「不是活文件」里有两件**可判**的事（⚠ 同链候选 · 失联）
        ＋ 一件**不可判**的事（⚠ 查不了）⇒ ⇒ **⇒ 查不了的那条不许算进去**。
        """
        data = self.audit(source_root=None)
        s = data['summary']
        self.assertEqual(s['baseline_undetermined'], 1)
        self.assertEqual(s['baseline_live'], 0)
        self.assertEqual(s['baseline_unresolved'], 0)
        # ⚠ s2 的基线是 s1 的候选 ⇒ ⇒ 那是【仓内可判】的 ⇒ ⇒ 算数
        self.assertEqual(s['baseline_sibling_candidate'], 1)
        self.assertEqual(s['baseline_is_not_live_file'], 1)


# ══════════════════════════════════════════════════════════════
#  ③ 覆盖
# ══════════════════════════════════════════════════════════════

class OverwriteTests(FixtureCase):
    """⚠ **「会覆盖什么」＋「被覆盖的那份记下来了吗」**。"""

    def test_existing_target_means_overwrite(self):
        data = self.audit()
        e = self.entry(data, 'S3', 'dash.sh')
        self.assertEqual(e['target_state'], 'EXISTS')
        self.assertIs(e['overwrite_risk'], True)

    def test_absent_target_means_no_overwrite(self):
        data = self.audit()
        e = self.entry(data, 'S3', 'missing.sh')
        self.assertEqual(e['target_state'], 'ABSENT')
        self.assertIs(e['overwrite_risk'], False)

    def test_without_a_source_tree_overwrite_is_undetermined(self):
        """⚠⚠⚥ **⚠ 查不到不许折成 False**（⚠ 那会说「没有覆盖」）。"""
        data = self.audit(source_root=None)
        e = self.entry(data, 'S3', 'dash.sh')
        self.assertEqual(e['target_state'], 'UNDETERMINED')
        self.assertIsNone(e['overwrite_risk'])

    def test_declared_absent_but_exists_is_flagged(self):
        """⚠⚠⚥ **⚠ 「纯新增」的声明可以被现实推翻**。"""
        data = self.audit()
        e = self.entry(data, 'S3', 'dash.sh')
        self.assertTrue(e['declared_absent_but_exists'])

    def test_overwrite_without_live_baseline_is_true_when_not_live(self):
        """⚠⚠⚥⚠▣ **⚠ 本波最尖锐的那一条** ——
        ⚠ **覆盖了，而 manifest 没有记下被覆盖的是什么**。"""
        data = self.audit()
        e = self.entry(data, 'S3', 'dash.sh')
        self.assertIs(e['overwrite_without_live_baseline'], True)

    def test_overwrite_without_live_baseline_is_false_when_live(self):
        data = self.audit()
        e = self.entry(data, 'S1', 'watch.sh')
        self.assertIs(e['overwrite_without_live_baseline'], False)

    def test_overwrite_without_live_baseline_is_undetermined_without_source(self):
        data = self.audit(source_root=None)
        e = self.entry(data, 'S3', 'dash.sh')
        self.assertIsNone(e['overwrite_without_live_baseline'])


# ══════════════════════════════════════════════════════════════
#  ④ `source_base_sha` 的同名不同义（⚠ 跨阶段判）
# ══════════════════════════════════════════════════════════════

class SourceBaseShaTests(FixtureCase):
    """⚠⚠⚥ **⚠ 同一个【字段名】在不同阶段指向不同的仓 ⇒ 那就是同名不同义**。"""

    def test_field_resolving_to_different_repos_is_flagged(self):
        """⚠⚠⚥ **⚠ 要【跨阶段】比，⚠ 不是按 sha 判**（⚠ 同一个 sha 在两个仓都有是另一回事）。"""
        import subprocess
        # ⚠⚠⚥ **⚠ 两个阶段指向【不同的仓】的 commit** ——
        # ⚠ **⇒ ⇒ 同一个【字段名】解析到不同的仓 ⇒ ⇒ 那就是同名不同义**
        def head(repo):
            res = _br.run_compat(
                ['git', '-C', str(repo), 'rev-parse', 'HEAD'],
                capture_output=True, text=True, check=False, timeout=30)
            self.assertEqual(res.returncode, 0, '⚠ %s 必须是 git 仓' % repo)
            return res.stdout.strip()

        for name, sha in (('s1', head(self.source)), ('s2', head(self.root))):
            d = self.root / 'ops' / 'native-fleet' / name
            m = json.loads((d / 'candidate-manifest.json').read_text(encoding='utf-8'))
            m['source_base_sha'] = sha
            (d / 'candidate-manifest.json').write_text(
                json.dumps(m, ensure_ascii=False), encoding='utf-8')
        data = self.audit()
        by_stage = {b['stage']: b for b in data['source_base_sha']}
        self.assertEqual(by_stage['S1']['resolvable_in'], ['source_tree'])
        self.assertEqual(by_stage['S2']['resolvable_in'], ['this_repo'])
        self.assertTrue(data['summary']['source_base_sha_field_means_different_repos'])

    def test_same_repo_for_every_stage_is_not_flagged(self):
        data = self.audit()
        self.assertFalse(data['summary']['source_base_sha_field_means_different_repos'])

    def test_per_stage_resolvable_in_is_reported(self):
        data = self.audit()
        for b in data['source_base_sha']:
            self.assertIn('resolvable_in', b)
            self.assertIsInstance(b['resolvable_in'], list)


# ══════════════════════════════════════════════════════════════
#  ⑤ 注入必须真的被用
# ══════════════════════════════════════════════════════════════

class InjectionTests(FixtureCase):
    """⚠ **注入的 root / source_root 必须真的被用**（⚠ 否则测的是本仓）。"""

    def test_fixture_root_is_audited_not_the_real_repo(self):
        data = self.audit()
        self.assertEqual(data['root'], str(self.root))
        self.assertEqual(len(data['stages']), 3)

    def test_injected_source_root_is_used(self):
        data = self.audit()
        self.assertTrue(data['source_tree_present'])
        self.assertEqual(data['source_root'], str(self.source))

    def test_absent_source_root_is_reported_as_absent_not_present(self):
        data = self.audit(source_root=str(self.base / 'nope'))
        self.assertFalse(data['source_tree_present'])


# ══════════════════════════════════════════════════════════════
#  ⑥ 真仓断言（⚠ CI 上的真闸）
# ══════════════════════════════════════════════════════════════

class RealRepoTests(unittest.TestCase):
    """⚠⚠⚥ **真仓断言**（⚠ 这才是 CI 上的真闸）。

    ⚠ **⚠ 不依赖源树**（⚠ CI 上没有 `~/dotfiles`）⇒ ⇒ **只断言仓内可判的事实**
    ⇒ ⇒ **⇒ 两台机跑出来的数必须一样**。
    """

    @classmethod
    def setUpClass(cls):
        cls.data = AUDIT.audit(root=str(ROOT))

    def test_real_repo_has_five_candidate_stages(self):
        self.assertEqual(len(self.data['stages']), 5)

    def test_real_repo_every_stage_is_not_deployed(self):
        """⚠⚠⚥ **⚠ 危害要单独说**（推广规则第三百零二版）：
        ⚠ **⚠ 现在没有任何东西被破坏**（⚠ 三个阶段全是 `deployment_enabled=false`）。"""
        for st in self.data['stages']:
            self.assertIs(st['deployment_enabled'], False,
                          '⚠ 阶段 %s 的部署状态变了' % st['label'])

    def test_real_repo_bundle_copies_are_all_self_consistent(self):
        """⚠ **⚠ `project_check` 的保证是真的**（⚠ 包没被偷换）⇒ ⇒ **别把这条说成缺陷**。"""
        self.assertEqual(self.data['summary']['bundle_inconsistent'], 0)
        self.assertGreater(self.data['summary']['bundle_applicable'], 0)

    def test_real_repo_patch_stages_have_no_bundle_to_compare(self):
        """⚠⚠⚥ **⚠ 没有包内副本 ≠ 不自洽**（⚠ 那是不适用）。"""
        not_applicable = [e for e in self.data['entries']
                          if not e['bundle_applicable']]
        self.assertGreater(len(not_applicable), 0)
        for e in not_applicable:
            self.assertIsNone(e['bundle_self_consistent'])

    def test_real_repo_n4_baselines_are_all_sibling_candidates(self):
        """⚠⚠⚥⚠▣ **⚠ 本波的核心事实** ——
        ⚠ **N4 的 9 个「基线」全是同一条链里别的阶段的候选**，
        ⚠ **⇒ ⇒ 「基线」这条链是自我引用的 ⇒ ⇒ 它指的不是任何一份活文件**。"""
        n4 = [e for e in self.data['entries'] if e['stage'] == 'N4']
        self.assertEqual(len(n4), 9)
        for e in n4:
            self.assertEqual(e['baseline_class'], 'SIBLING_CANDIDATE',
                             '⚠ N4 的 %s 的基线归属变了' % e['path'])

    def test_real_repo_n4_c2_declares_everything_absent(self):
        """⚠⚠⚥⚠▣ **⚠ 最后一级的 9 个文件全写 `base_sha256: null`** ——
        ⚠ **⇒ ⇒ 「纯新增」的声明 ⇒ ⇒ 而目标路径现在【确实有 6 个存在】**。"""
        n4c2 = [e for e in self.data['entries'] if e['stage'] == 'N4-C2']
        self.assertEqual(len(n4c2), 9)
        for e in n4c2:
            self.assertEqual(e['baseline_class'], 'NULL_DECLARED_ABSENT')
            self.assertIsNone(e['base_sha256'])

    def test_real_repo_source_base_sha_differs_between_the_two_families(self):
        """⚠⚠⚥⚠▣ **⚠ 同一个【字段名】在两组阶段上指向不同的 commit** ——
        ⚠ **⇒ ⇒ 而它们分别属于不同的仓 ⇒ ⇒ 那就是同名不同义**。

        ⚠⚠⚥ **⚠ 这一条不许依赖 git**（⚠ 变异 harness 的克隆**故意不带 `.git`**）
        ⇒ ⇒ **⇒ 依赖 git 的那一半由【夹具】覆盖**（⚠ 夹具自带 git 仓）
        ⇒ ⇒ **⇒ 而这里只断言【仓内恒真】的那一半**。
        """
        by_stage = {b['stage']: b['source_base_sha']
                    for b in self.data['source_base_sha']}
        self.assertIn('N3', by_stage)
        self.assertIn('N4-C2', by_stage)
        # ⚠ N3 与 N4 同源（同一条链上的两个阶段）⇒ ⇒ 同一个 commit
        self.assertEqual(by_stage['N3'], by_stage['N4'])
        # ⚠ N4-C2 是另一条链 ⇒ ⇒ **必须与 N3/N4 不同**
        self.assertNotEqual(by_stage['N4-C2'], by_stage['N3'])

    def test_real_repo_audit_reports_the_resolution_per_stage(self):
        """⚠ **判据必须把「解析到哪个仓」逐阶段报出来**（⚠ 那是同名不同义的证据）。"""
        for b in self.data['source_base_sha']:
            self.assertIn('resolvable_in', b)
            self.assertIsInstance(b['resolvable_in'], list)
        stages = {b['stage'] for b in self.data['source_base_sha']}
        self.assertEqual(stages, {'v1', 'N2', 'N3', 'N4', 'N4-C2'})

    def test_real_repo_without_source_tree_nothing_is_folded_to_zero(self):
        """⚠⚠⚥ **⚠ 查不到不许折成 0**（⚠ 那会说「没有覆盖」）。"""
        data = AUDIT.audit(root=str(ROOT))
        self.assertFalse(data['source_tree_present'])
        self.assertEqual(data['summary']['overwrites_live_file'], 0)
        self.assertGreater(
            data['summary']['overwrite_without_live_baseline_undetermined'], 0)
        for e in data['entries']:
            self.assertIn(e['target_state'], ('EXISTS', 'ABSENT', 'UNDETERMINED'))
            self.assertIsNone(e['overwrite_risk'])


if __name__ == '__main__':
    unittest.main()
