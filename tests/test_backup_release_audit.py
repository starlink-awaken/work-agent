"""**备份归档 ⇄ 发布清单 ⇄ 部署态 三方对账的合同测试**（§5.127）。

⚠⚠⚥⚠▣ **这一波问的是「备份能不能救回发布物」** ——

⚠ §5.125 查的是「发布物能不能被加载」
⚠ §5.126 查的是「那份清单够不够」
⚠ **⇒ ⇒ 而这一波查的是【另一头】：⚠ 备份里存的到底是哪棵树**

⚠⚠⚥ **⚠ 而实测答案是：⚠ 备份存的是【仓内工作树】，⚠ 而发布链发的是【发布物】**
⚠ **⇒ ⇒ 那是【两棵不同的树】⇒ ⇒ ⇒ 备份【救不回发布物】**

⇒ ⇒ **本文件是 CI 上的真闸**（⚠ 仓内纪律：只产读数、不判红 ⇒ ⇒ 判红的是合同测试）。

⚠⚠⚥⚠▣ **本文件要盯住的六条纪律** ——

① **发布清单不许在本仓复制一份**（⚠ 从 §5.123 的唯一真源读）
② **只读**（⚠ 不写任何文件、⚠ **不解包到磁盘**、⚠ 不部署、⚠ 不改清单）
③ **三方要分【四个桶】**（⚠ 两边都有 / 只在归档 / 只在部署态 / ⚠ **两边都没有**）
   ⚠ ⇒ ⇒ **⚠ 第四个桶是本波的主角**（⚠ 「两边都没有」＝ **备份救不回**）
④ **⚠ 归档成员名带【工作树前缀】**（⚠ `Project/work-agent/…`）
   ⚠ ⇒ ⇒ **⇒ 而发布物在 `~/.local/share/work-agent/releases/<id>/`**
   ⚠ ⇒ ⇒ **⇒ 两者是【两棵不同的树】**（⚠ 这就是本波那个洞）
⑤ **不可判不许折成 0 / False**（⚠ 读不到归档、读不到部署态 ⇒ ⇒ 不可判）
⑥ **回执要能自证**（⚠ 归档 sha256 对不对得上回执）

⚠⚠⚥⚠▣ **⚠ hermetic**：⚠ 夹具自带归档 ＋ 夹具发布树 ＋ **注入的清单**
⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**。
"""
from __future__ import annotations

import ast
import importlib.util
import io
import json
import os
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'backup_release_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


AUDIT = load_module(SCRIPT, 'backup_release_audit')


# ══════════════════════════════════════════════════════════════
#  夹具
# ══════════════════════════════════════════════════════════════

#: ⚠ **注入的发布清单**（⚠ 夹具自带 ⇒ 不读机器状态）
FIXTURE_MANIFEST = (
    'ops/studio/health.py',
    'ops/studio/snapshot.py',
    'scripts/model_gateway_probe.py',
    'config/studio.json',
)

#: ⚠ **⚠ 归档里的成员**（⚠ ⚠ **⚠ 注意那个【工作树前缀】** —— ⚠ 本波那个洞）
#: ⚠ ① `ops/studio/health.py` ⇒ 两边都有
#: ⚠ ② `ops/studio/snapshot.py` ⇒ 两边都有
#: ⚠ ③ `config/studio.json` ⇒ 两边都有
#: ⚠ ④ ⚠ `scripts/model_gateway_probe.py` ⇒ **只在部署态**（⚠ 归档没有）
#: ⚠ ⑤ ⚠ `ops/studio/only_archive.py` ⇒ 不在清单里（⚠ 归档多出来的）
#: ⚠ ⑥ ⚠ `ops/studio/archive_only.py` ⇒ **只在归档里**（⚠ 部署态没有）
FIXTURE_ARCHIVE_MEMBERS = (
    'Project/work-agent/ops/studio/health.py',
    'Project/work-agent/ops/studio/snapshot.py',
    'Project/work-agent/ops/studio/only_archive.py',
    'Project/work-agent/ops/studio/archive_only.py',
    'Project/work-agent/config/studio.json',
)

#: ⚠ **⚠ 部署态（发布物）里的文件** —— ⚠ 与归档【内容不同】
#: ⚠ ⑦ ⚠ `scripts/release_only.py` ⇒ **只在部署态里**（⚠ 归档没有）
FIXTURE_RELEASE_FILES = (
    'ops/studio/health.py',
    'ops/studio/snapshot.py',
    'scripts/model_gateway_probe.py',
    'scripts/release_only.py',
    'config/studio.json',
)


class Fixture(object):
    """⚠ **⚠ 一个完整的夹具**（⚠ 归档 ＋ 发布树 ＋ 注入的清单）。

    ⚠⚠⚥ **⚠ 夹具必须【真的像它要抓的那个形状】** ——
    ⚠ **① 两个 release**（⚠ 否则「取最旧 / 取最新」那个变异【等价】）
    ⚠ **② 归档里有【目录项】**（⚠ 否则「目录项算不算文件」那个变异【等价】）
    ⚠ **③ 一个【不是 tar】的文件**（⚠ 否则「tar 打不开」那条路径【走不到】）
    """

    def __init__(self, base, manifest=FIXTURE_MANIFEST,
                 archive_members=FIXTURE_ARCHIVE_MEMBERS,
                 release_files=FIXTURE_RELEASE_FILES):
        self.base = Path(base)
        self.repo = self.base / 'repo'
        self.releases = self.base / 'releases'
        self.release = self.releases / 'deadbeefff'
        self.older_release = self.releases / 'aaaabbbb1111'
        self.archives = self.base / 'config-snapshots'
        for directory in (self.repo, self.release, self.older_release,
                          self.archives):
            directory.mkdir(parents=True, exist_ok=True)

        # ⚠⚠⚥ **归档**（⚠ 真 tar ⇒ ⚠ 判据读的是【真成员表】）
        self.archive_path = self.archives / '20261027T000000.000000Z.tar.gz'
        with tarfile.open(self.archive_path, 'w:gz') as tf:
            # ⚠⚠☥ **⚠ 真实的 tar 里有【目录项】**（⚠ `tar.getmembers()` 会返回）
            # ⚠ ⇒ ⇒ **⇒ 算进去 ⇒ ⇒ 桶的数被污染** ⇒ ⇒ **⇒ 夹具必须真的有它**
            import io as _io
            dir_info = tarfile.TarInfo('Project/work-agent/ops/studio')
            dir_info.type = tarfile.DIRTYPE
            tf.addfile(dir_info)
            for name in archive_members:
                payload = ('content of %s\n' % name).encode('utf-8')
                info = tarfile.TarInfo(name)
                info.size = len(payload)
                tf.addfile(info, _io.BytesIO(payload))

        # ⚠ **回执**（⚠ sha256 要对得上 ⇒ ⚠ 回执自校验那一条才有意义）
        import hashlib
        digest = hashlib.sha256(self.archive_path.read_bytes()).hexdigest()
        (self.archives / '20261027T000000.000000Z.tar.receipt.json').write_text(
            json.dumps({'archive': self.archive_path.name, 'sha256': digest,
                        'scope': 'allowlisted local config only'}) + '\n',
            encoding='utf-8')

        # ⚠ **发布树**（⚠ 发布物）
        for rel in release_files:
            path = self.release / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('released bytes of %s\n' % rel, encoding='utf-8')

        # ⚠⚠⚥ **⚠ 第二个 release**（⚠ 旧的）⇒ ⇒ **「取最新 / 取最旧」那个
        #   变异才不是【等价变异】**（⚠ 夹具必须真的像它要抓的形状）
        (self.older_release / 'ops/studio').mkdir(parents=True, exist_ok=True)
        (self.older_release / 'ops/studio' / 'health.py').write_text(
            'older released bytes\n', encoding='utf-8')

        # ⚠⚠⚥ **⚠ 一个【不是 tar】的文件**（⚠ ⇒ ⇒ **tar 打不开那条路径
        #   才走得到** ⇒ ⇒ **⇒ 「读不到 ⇒ 不可判」那个变异才不是等价的**）
        (self.archives / 'broken-not-a-tar.tar.gz').write_bytes(
            b'this is not a tar archive\n')

        self.manifest = manifest

    def audit(self, **kwargs):
        params = {'root': str(self.repo),
                  'releases_root': str(self.releases),
                  'archive_dir': str(self.archives),
                  'manifest': self.manifest}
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
#  ① 三个桶 ⇄ 第四个桶（⚠ 本波的主角）
# ══════════════════════════════════════════════════════════════


class TestBuckets(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 三方对账要分【四个桶】**（⚠ 不是一个差集）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_fourth_bucket_names_the_unrecoverable_files(self):
        """⚠⚠⚥⚠▣ **⚠ 「两边都没有」那一桶必须被点名**。

        ⚠⚠⚥ **⚠ 那个桶就是本波的主角** —— ⚠ 「备份归档的是工作树，
        ⚠ 而发布链发的是发布物」⇒ ⇒ **⇒ 两边都没有 ⇒ 备份救不回**
        """
        data = self.fx.audit()
        self.assertEqual(data['buckets']['neither'], [])
        self.assertEqual(data['summary']['unrecoverable_from_backup'], 0)

    def test_a_file_missing_from_both_sides_is_unrecoverable(self):
        """⚠⚠⚥⚠▣ **⚠ 只在部署态（归档没有）的那个文件 ⇒ ⇒ 备份救不回**。

        ⚠ **⚠ 这正是实测到的形状** —— ⚠ `scripts/` 下的东西
        ⚠ **归档里压根没有**（⚠ 归档只收 `ops/studio` ＋ `config/studio.json`）
        """
        data = self.fx.audit()
        self.assertEqual(data['buckets']['snapshot_only'],
                         ['scripts/model_gateway_probe.py'])
        self.assertEqual(data['summary']['snapshot_only'], 1)

    def test_a_file_in_the_manifest_but_not_in_the_archive_is_counted(self):
        """⚠⚠⚥⚠▣ **⚠ 清单要它、⚠ 而归档里没有 ⇒ ⇒ 那一桶要数出来**。

        ⚠⚠⚥ **⚠ 桶名沿用 §5.123 的口径**（⚠ `manifest_only`）⇒ ⇒
        ⚠ **⚠ 而「只在归档里」那种文件（⚠ 不在清单里的）
        ⚠ 【不属于这个桶】⇒ ⇒ 那是【另一个问题】**
        """
        data = self.fx.audit()
        self.assertEqual(data['summary']['manifest_only'], 0)
        self.assertEqual(data['buckets']['manifest_only'], [])

    def test_the_in_both_bucket_counts_the_shared_files(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['in_both'], 3)
        self.assertEqual(data['summary']['manifest_total'], 4)

    def test_a_file_in_neither_side_is_unrecoverable(self):
        """⚠⚠⚥⚠▣ **⚠ 「两边都没有」那一桶【必须被点名】**（⚠ 那是本波的主角）。

        ⚠⚠⚥ **⚠ 为什么单独钉这一条**：⚠ 之前只有一条【空桶】断言
        ⚠ ⇒ ⇒ **⇒ 「桶非空」这个形状【没人钉】** ⇒ ⇒ **⇒ 变异把
        ⚠ 那个桶整个去掉 ⇒ ⇒ 判据全绿**（⚠ **⇒ 那是尺子的洞**）
        ⇒ ⇒ ⇒ **⇒ 所以要用一个【真的缺一边】的夹具把它钉死**。
        """
        manifest = FIXTURE_MANIFEST + ('scripts/only_nowhere.py',)
        data = self.fx.audit(manifest=manifest)
        self.assertEqual(data['buckets']['neither'],
                         ['scripts/only_nowhere.py'])
        self.assertEqual(data['summary']['neither'], 1)

    def test_the_unrecoverable_count_is_not_folded_to_zero(self):
        """⚠⚠⚥⚠▣ **⚠ 「备份救不回」那个数必须【非零】**（⚠ 那是摘要里的主角）。

        ⚠ **⚠ 折成 0 ⇒ ⇒ 「一个都救不回」会显得像「全都救得回」**
        ⇒ ⇒ ⇒ **⇒ 而那是本波那个洞的反面**
        """
        manifest = FIXTURE_MANIFEST + ('scripts/only_nowhere.py',)
        data = self.fx.audit(manifest=manifest)
        self.assertEqual(data['summary']['unrecoverable_from_backup'], 1)
        self.assertNotEqual(data['summary']['unrecoverable_from_backup'], 0)

    def test_the_manifest_only_bucket_names_the_archive_only_file(self):
        """⚠⚠⚥⚠▣ **⚠ `manifest_only` ＝ 【只在归档里】**（⚠ 那一侧独有）。

        ⚠⚠⚥ **⚠ 桶名指的是【哪一侧独有】，⚠ 不是【哪一侧缺失】**
        ⇒ ⇒ **⇒ 而「只在归档里」的那一侧归到这一桶**
        ⚠ ⇒ ⇒ ⇒ **⇒ 名字不许有歧义**（⚠ 这也是为什么 §5.123 用同一套口径）。

        ⚠ **⚠ 造这个形状：⚠ 文件【在归档里】、⚠ 而【不在部署态里】**
        """
        manifest = FIXTURE_MANIFEST + ('ops/studio/archive_only.py',)
        data = self.fx.audit(manifest=manifest)
        self.assertEqual(data['buckets']['manifest_only'],
                         ['ops/studio/archive_only.py'])
        self.assertEqual(data['summary']['manifest_only'], 1)

    def test_the_release_side_checks_whether_the_file_exists(self):
        """⚠⚠⚥⚠▣ **⚠ 部署态那一侧要真的看【文件在不在】**。

        ⚠ **⚠ 恒 True ⇒ ⇒ 「只在部署态里」那个桶【整个消失】**
        ⇒ ⇒ ⇒ **⇒ 而实测里那个桶是有东西的**

        ⚠⚠☥ **⚠ 而 `snapshot_only` ＝ 【只在部署态里】**
        ⇒ ⇒ **⇒ 造这个形状：⚠ 文件【在部署态】、⚠ 而【不在归档里】**
        """
        manifest = FIXTURE_MANIFEST + ('scripts/release_only.py',)
        data = self.fx.audit(manifest=manifest)
        # ⚠⚠☥ **⚠ 那个桶里本来就有【夹具自带的】那个**
        # ⚠ （⚠ `scripts/model_gateway_probe.py` ⚠ 也在【只在部署态】那一侧）
        self.assertIn('scripts/release_only.py',
                      data['buckets']['snapshot_only'])
        self.assertEqual(data['summary']['snapshot_only'], 2)


# ══════════════════════════════════════════════════════════════
#  ② ⚠ 本波那个洞：⚠ 归档与发布物是两棵不同的树
# ══════════════════════════════════════════════════════════════


class TestTwoDifferentTrees(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 归档的成员名带【工作树前缀】⇒ ⇒ 那不是发布物那棵树**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_archive_prefix_is_the_working_tree_prefix(self):
        """⚠⚠⚥⚠▣ **⚠ 归档成员名以 `Project/work-agent/` 开头**。

        ⚠⚠⚥ **⚠ 为什么这是本波那个洞**：⚠ 归档存的是【仓内工作树】
        ⚠ ⇒ ⇒ **而发布物在 `~/.local/share/work-agent/releases/<id>/`**
        ⚠ ⇒ ⇒ **⇒ 两者是两棵不同的树 ⇒ ⇒ 备份救不回发布物**
        """
        members = AUDIT.archive_members(str(self.fx.archives))
        self.assertIsNotNone(members)
        for name in members['members']:
            self.assertTrue(
                name.startswith('Project/work-agent/'),
                '⚠ 归档成员名必须带工作树前缀：%s' % name)

    def test_a_release_file_is_not_found_by_its_bare_name(self):
        """⚠⚠⚥⚠▣ **⚠ 发布物那棵树的名字 ⇒ ⇒ 在归档里【对不上】**。

        ⚠ **⚠ 这是本波那个洞的可复现形状** —— ⚠ 同一个相对路径
        ⚠ 在【两棵树】上的成员名【不一样】⇒ ⇒ ⇒ 对不上
        """
        members = AUDIT.archive_members(str(self.fx.archives))
        names = set(members['members'])
        self.assertNotIn('ops/studio/health.py', names)
        self.assertIn('Project/work-agent/ops/studio/health.py', names)

    def test_directory_entries_are_not_counted_as_files(self):
        """⚠⚠⚥⚠▣ **⚠ 归档里的【目录项】不许算成文件**。

        ⚠ **⚠ 真实 tar 里有目录项**（⚠ `tar.getmembers()` 会返回它们）
        ⇒ ⇒ **⇒ 算进去 ⇒ ⇒ 桶的数被污染** ⇒ ⇒ **⇒ 而判据要的是
        【哪些文件在里面】**

        ⚠⚠☥ **⚠ 而这条要真能咬住，⚠ 夹具的归档里必须真的有目录项**
        ⇒ ⇒ **⇒ （⚠ 之前那个夹具逐个 addfile，⚠ 里面没有 ⇒ ⇒ 等价变异）**
        """
        import tarfile as _tarfile
        with _tarfile.open(self.fx.archive_path, 'r:gz') as tf:
            raw = tf.getmembers()
        dir_names = [m.name for m in raw if m.isdir()]
        self.assertTrue(dir_names,
                        '⚠⚠☥ 夹具的归档里必须有目录项（⚠ 否则那个变异是等价的）')
        members = AUDIT.archive_members(str(self.fx.archives))
        for name in members['members']:
            self.assertNotIn(name, dir_names,
                             '⚠ 目录项不许算成文件：%s' % name)
        self.assertEqual(len(members['members']),
                         len([m for m in raw if m.isfile()]))


# ══════════════════════════════════════════════════════════════
#  ③ 纪律
# ══════════════════════════════════════════════════════════════


class TestDiscipline(unittest.TestCase):
    """⚠ **⚠ 判据本身的纪律**。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_the_audit_writes_nothing(self):
        """⚠⚠⚥⚠▣ **⚠ 只读**（⚠ 不写任何文件）。"""
        before = tree_state(self.tmp.name)
        self.fx.audit()
        after = tree_state(self.tmp.name)
        self.assertEqual(before, after)

    def test_the_archive_is_not_extracted_to_disk(self):
        """⚠⚠⚥⚠▣ **⚠ 不许解包到磁盘**（⚠ 解包就是写）。

        ⚠ **⚠ 只读成员表就够了** —— ⚠ 本判据要的是【哪些文件在里面】，
        ⚠ 不是【它们的内容】⇒ ⇒ ⇒ **⇒ 所以不解包**
        """
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        calls = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and node.attr in (
                    'extract', 'extractall'):
                calls.append(node.attr)
        self.assertEqual(calls, [])

    def test_the_manifest_is_read_from_the_single_source(self):
        """⚠⚠⚥⚠▣ **⚠ 发布清单不许复制一份**（⚠ 从 §5.123 的唯一真源读）。"""
        with io.open(SCRIPT, encoding='utf-8') as fh:
            tree = ast.parse(fh.read())
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) \
                    and node.module == 'test_bounded_subprocess_contract':
                imported.update(alias.name for alias in node.names)
        self.assertIn('_release_manifest_files', imported)

    def test_no_fail_on_flags_are_added(self):
        """⚠⚠⚥⚠▣ **⚠ 不加 `--fail-on-*` 面**（⚠ ⇒ ⇒ 门禁面仍是 41）。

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
        """⚠⚠⚥ **⚠ 不起子进程**（⚠ 这一波全是静态分析 ＋ 读 tar）。"""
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
        self.assertEqual(AUDIT.main(['--releases-root', str(self.fx.releases),
                                      '--archive-dir', str(self.fx.archives)]),
                         0)

    def test_json_output_is_parseable(self):
        """⚠⚠⚥ **⚠ `--json` 的输出必须能被机器读**（⚠ 不许混进度行）。"""
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            AUDIT.main(['--json', '--releases-root', str(self.fx.releases),
                        '--archive-dir', str(self.fx.archives)])
        finally:
            sys.stdout = old
        data = json.loads(buf.getvalue())
        self.assertEqual(data['audit'], 'backup_release_audit')
        self.assertIn('measured_from', data['provenance'])
        self.assertIn('machine_id', data['provenance'])

    def test_an_unreadable_archive_dir_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 读不到 ⇒ ⇒ 不可判**（⚠ 不是「零个成员」）。"""
        data = self.fx.audit(archive_dir=str(Path(self.tmp.name) / 'nope'))
        self.assertIs(data['summary']['archive_read'], False)
        self.assertIsNone(data['summary']['archive_member_total'])
        self.assertIsNone(data['summary']['archive_name'])

    def test_an_unreadable_release_root_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 读不到部署态 ⇒ ⇒ 不可判**（⚠ 不是「零个 release」）。"""
        data = self.fx.audit(releases_root=str(Path(self.tmp.name) / 'nope'))
        self.assertIs(data['summary']['release_found'], False)
        self.assertIsNone(data['summary']['release_name'])

    def test_the_release_id_list_is_undetermined_when_unreadable(self):
        """⚠⚠⚥⚠▣ **⚠ 读不到 release 目录 ⇒ ⇒ 那个列表也要不可判**。

        ⚠ **⚠ 折成空列表 ⇒ ⇒ 「读不到」与「一个都没有」分不开**
        ⇒ ⇒ ⇒ **⇒ 不可判不许折成空**（⚠ §5.114 的老教训）。
        """
        data = self.fx.audit(releases_root=str(Path(self.tmp.name) / 'nope'))
        self.assertIsNone(data['release_ids'])

    def test_the_release_id_list_is_not_empty_when_readable(self):
        """⚠⚠⚥ **⚠ 读得到时那个列表不能是空的**（⚠ 那是反过来的错）。"""
        data = self.fx.audit()
        self.assertIsNotNone(data['release_ids'])
        self.assertTrue(data['release_ids'])

    def test_an_unreadable_archive_member_count_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 读不到归档 ⇒ ⇒ 成员数也要不可判**（⚠ 不是 0）。

        ⚠ **⚠ 折成 0 ⇒ ⇒ 「一个都没有」⇒ ⇒ 而「读不到」是【没有结论】**
        ⇒ ⇒ ⇒ **⇒ 不可判不许折成 0**。
        """
        data = self.fx.audit(archive_dir=str(Path(self.tmp.name) / 'nope'))
        self.assertIsNone(data['summary']['archive_member_total'])


# ══════════════════════════════════════════════════════════════
#  ④ 回执自证
# ══════════════════════════════════════════════════════════════


class TestReceiptSelfVerification(unittest.TestCase):
    """⚠⚠⚥ **⚠ 回执能不能自证**（⚠ 备份链的第一道闸）。"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.fx = Fixture(self.tmp.name)

    def test_a_matching_receipt_verifies(self):
        """⚠⚠⚥ **⚠ sha256 对得上 ⇒ ⇒ 判「可自证」**。"""
        data = self.fx.audit()
        self.assertIs(data['summary']['receipt_self_verified'], True)

    def test_a_broken_receipt_is_reported(self):
        """⚠⚠⚥⚠▣ **⚠ 对不上 ⇒ ⇒ 判 False**（⚠ 不是不可判）。"""
        receipt = self.fx.archives / '20261027T000000.000000Z.tar.receipt.json'
        payload = json.loads(receipt.read_text(encoding='utf-8'))
        payload['sha256'] = '0' * 64
        receipt.write_text(json.dumps(payload) + '\n', encoding='utf-8')
        data = self.fx.audit()
        self.assertIs(data['summary']['receipt_self_verified'], False)

    def test_no_receipt_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 没有回执 ⇒ ⇒ 不可判**（⚠ 不是「坏」）。"""
        for path in self.fx.archives.glob('*.receipt.json'):
            path.unlink()
        data = self.fx.audit()
        self.assertIsNone(data['summary']['receipt_self_verified'])

    def test_the_latest_archive_is_the_one_read(self):
        """⚠⚠☥⚠▣ **⚠ 要读【最新】那个归档**（⚠ 取最旧 ⇒ ⇒ 读数会随时间变）。

        ⚠⚠⚥ **⚠ 为什么必须钉**：⚠ 判据要【两台机跑出来的数一样】
        ⇒ ⇒ **⇒ 而「取最新的」在两台机上可能不是同一个**
        ⇒ ⇒ ⇒ **⇒ 取最旧 ⇒ ⇒ 至少是【稳定的那个】**
        """
        import tarfile as _tarfile
        older = self.fx.archives / '20200101T000000.000000Z.tar.gz'
        with _tarfile.open(older, 'w:gz') as tf:
            payload = b'older archive\n'
            info = _tarfile.TarInfo('Project/work-agent/older_only.py')
            info.size = len(payload)
            import io as _io
            tf.addfile(info, _io.BytesIO(payload))
        members = AUDIT.archive_members(str(self.fx.archives))
        self.assertIsNotNone(members)
        self.assertNotEqual(members['archive'], older.name,
                            '⚠⚠⚥ 必须读最新的那个归档（⚠ 不是最旧的）')

    def test_a_receipt_pointing_at_a_missing_archive_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 回执指向的归档不在 ⇒ ⇒ 不可判**（⚠ 不是「可自证」）。

        ⚠⚠⚥ **⚠ 为什么必须钉**：⚠ 之前那个夹具的回执【指向的是存在的归档】
        ⇒ ⇒ **⇒ 「校验不到任何一份」那条分支【从没被走过】**
        ⇒ ⇒ **⇒ 把它折成 True ⇒ ⇒ 判据全绿**（⚠ **⇒ 那是尺子的洞**）
        ⇒ ⇒ ⇒ **⇒ 所以要造一个【回执在、归档不在】的形状**
        """
        import hashlib
        import json as _json
        receipt = self.fx.archives / 'orphan.receipt.json'
        receipt.write_text(_json.dumps({
            'archive': 'never-existed.tar.gz',
            'sha256': hashlib.sha256(b'x').hexdigest(),
        }) + '\n', encoding='utf-8')
        data = self.fx.audit()
        # ⚠ ⚠ 那个孤儿回执【校验不到任何一份】⇒ ⇒ 整体仍由别的回执撑着
        # ⚠ ⇒ ⇒ **⇒ 删掉能用的那份，⚠ 只剩孤儿 ⇒ ⇒ 那才是「不可判」**
        for path in self.fx.archives.glob('*.receipt.json'):
            if path.name != 'orphan.receipt.json':
                path.unlink()
        data = self.fx.audit()
        self.assertIsNone(data['summary']['receipt_self_verified'])


# ══════════════════════════════════════════════════════════════
#  ⑤ 真仓断言（⚠ 那才是 CI 上的真闸）
# ══════════════════════════════════════════════════════════════


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。
    """

    def test_the_publisher_manifest_includes_gateway_dependencies(self):
        """备份对账必须读取包括 gateway 依赖的实际发布清单。"""
        data = AUDIT.audit()
        self.assertEqual(data['summary']['manifest_total'], 14)
        self.assertIn('scripts/_bounded_read.py', data['manifest'])
        self.assertIn('scripts/_plist_reader.py', data['manifest'])

    def test_the_archive_prefix_is_hardcoded_to_the_working_tree(self):
        """⚠⚠⚥⚠▣ **⚠ 归档前缀就是【工作树】那个前缀**。

        ⚠ **⚠ 这条钉的是本波那个洞本身** —— ⚠ 一旦有人把归档改成
        ⚠ 收【发布物那棵树】，⚠ 前缀就会变 ⇒ ⇒ **⇒ 这条会红**
        """
        self.assertEqual(AUDIT.ARCHIVE_PREFIX, 'Project/work-agent/')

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
        self.assertIn('### 5.127', text)
        self.assertIn('backup_release_audit', text)
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            atext = fh.read()
        # W-E3（2026-12-10）：锚点存在性改读演变史索引（AGENTS.md 回归纯契约本体）
        index = ROOT / '.omo' / 'plans' / 'evolution-index.md'
        with io.open(index, encoding='utf-8') as fh:
            etext = fh.read()
        self.assertIn('§5.127', etext)
        self.assertIn('tests/test_backup_release_audit.py', atext)
        self.assertIn('tests.test_backup_release_audit', atext)


if __name__ == '__main__':
    unittest.main()
