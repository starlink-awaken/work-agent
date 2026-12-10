#!/usr/bin/env python3
"""**备份机制覆盖面审计的合同测试**（§5.128）。

⚠⚠⚥⚠▣ **hermetic**：⚠ 夹具自带【假仓根 ＋ 假家目录 ＋ 夹具归档 ＋ 夹具发布树 ＋ 夹具 launchd】
⚠ ⇒ ⇒ **不读机器状态** ⇒ ⇒ **两台机跑出来的数必须一样**。

⚠ **CI 上的真闸是这些合同测试**（⚠ 判据本身只产读数、⚠ 不判红）。

⚠⚠⚥ **本文件不许出现 `subprocess.run(timeout=)` / `check_output` / `check_call`**
⚠ （⚠ §5.115 的 POSIX 陷阱形状契约扫 `scripts/` ＋ `tests/`）。
"""
from __future__ import annotations

import ast
import io
import json
import os
import plistlib
import shutil
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))

import backup_scope_audit as AUDIT  # noqa: E402

SCRIPT = ROOT / 'scripts' / 'backup_scope_audit.py'

#: ⚠ 夹具里那支备份脚本的【12 项】白名单（⚠ 与仓内工作树那份同形）
FIXTURE_REPO_ITEMS = [
    '.config/work-agent/env.zsh',
    '.config/work-agent/requirements.lock',
    '.config/work-agent/proxy.zsh',
    '.config/work-agent/proxy-before.json',
    '.config/work-agent/terminal.zsh',
    '.config/starship.toml',
    'Library/Application Support/iTerm2/DynamicProfiles/WorkAgent.json',
    'Library/Application Support/Code/User/settings.json',
    'Library/Application Support/Cursor/User/settings.json',
    'Project/WorkAgent.code-workspace',
    'Project/work-agent/config/studio.json',
    'Project/work-agent/ops/studio',
]

#: ⚠ 夹具里那份【旧的】部署态白名单（⚠ 比仓内少 4 项 ⇒ ⇒ 少的是 Cursor 那一项）
FIXTURE_DEPLOYED_ITEMS = [
    '.config/work-agent/env.zsh',
    '.config/work-agent/requirements.lock',
    '.config/work-agent/proxy.zsh',
    '.config/work-agent/proxy-before.json',
    'Library/Application Support/Code/User/settings.json',
    'Project/WorkAgent.code-workspace',
    'Project/work-agent/config/studio.json',
    'Project/work-agent/ops/studio',
]

#: ⚠ 夹具里【这台机器上真的存在】的白名单项
FIXTURE_PRESENT = [
    'Library/Application Support/Code/User/settings.json',
    'Library/Application Support/Cursor/User/settings.json',
    'Project/work-agent/config/studio.json',
    'Project/work-agent/ops/studio',
]

#: ⚠ 夹具归档里的成员（⚠ 与白名单同坐标系：⚠ 相对 home）
FIXTURE_MEMBERS = (
    ['Library/Application Support/Code/User/settings.json',
     'Library/Application Support/Cursor/User/settings.json',
     'Project/work-agent/config/studio.json',
     'Project/work-agent/ops/studio/health.py',
     'Project/work-agent/ops/studio/snapshot.py']
)


def source_with_items(items):
    """⇒ 一份形如仓内那支备份脚本的源码（⚠ 白名单是 `home / '...'` 表达式）。"""
    lines = ['#!/usr/bin/env python3', 'from pathlib import Path', '',
             'def main():', '    home = Path.home()', '    selected = [']
    for item in items:
        lines.append("        home / '%s'," % item)
    lines.append('    ]')
    lines.append('    return selected')
    lines.append('')
    lines.append('')
    lines.append("if __name__ == '__main__':")
    lines.append('    main()')
    return '\n'.join(lines) + '\n'


class Fixture(object):
    """⚠ 一整套 hermetic 夹具（⚠ 假仓根 ＋ 假 home ＋ 假归档 ＋ 假发布树 ＋ 假 launchd）。"""

    def __init__(self, with_launchd=True, archive_members=None,
                 receipt_fields=None, repo_items=None, deployed_items=None,
                 present=None):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa78-scope-'))
        self.home = self.tmp / 'home'
        self.root = self.tmp / 'root'
        self.archive_dir = self.tmp / 'archives'
        self.releases_root = self.tmp / 'releases'
        self.launchd_dir = self.tmp / 'launchd'
        for directory in (self.home, self.root, self.archive_dir,
                          self.releases_root, self.launchd_dir):
            directory.mkdir(parents=True, exist_ok=True)

        repo_items = FIXTURE_REPO_ITEMS if repo_items is None else repo_items
        deployed_items = (FIXTURE_DEPLOYED_ITEMS if deployed_items is None
                          else deployed_items)
        present = FIXTURE_PRESENT if present is None else present

        self._write_source(self.root, repo_items)
        self._write_source(self.releases_root / 'be0d7cac5278', deployed_items)
        for item in present:
            target = self.home / item
            target.parent.mkdir(parents=True, exist_ok=True)
            if item.endswith('ops/studio'):
                target.mkdir(parents=True, exist_ok=True)
                (target / 'health.py').write_text('x\n', encoding='utf-8')
                (target / 'snapshot.py').write_text('y\n', encoding='utf-8')
            else:
                target.write_text('{}\n', encoding='utf-8')

        members = FIXTURE_MEMBERS if archive_members is None else archive_members
        self.archive_name = self._write_archive(members)
        self._write_receipt(receipt_fields)

        if with_launchd:
            self._write_launchd()

    def _write_source(self, base, items):
        target = base / AUDIT.SNAPSHOT_REL
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(source_with_items(items), encoding='utf-8')

    def _write_archive(self, members):
        name = '20261027T154223.145772Z.tar.gz'
        archive = self.archive_dir / name
        with tarfile.open(archive, 'w:gz') as tar:
            for member in members:
                info = tarfile.TarInfo(member)
                payload = b'x\n'
                info.size = len(payload)
                tar.addfile(info, io.BytesIO(payload))
            # ⚠⚠⚥ **目录项**（⚠ 真实归档里有 ⇒ ⇒ 别让判据把它当文件）
            directory = tarfile.TarInfo('Project/work-agent/ops/studio')
            directory.type = tarfile.DIRTYPE
            directory.size = 0
            tar.addfile(directory)
        return name

    def _write_receipt(self, extra):
        receipt = {'archive': self.archive_name,
                   'sha256': '0' * 64,
                   'scope': 'allowlisted local config only; no off-device backup claim'}
        if extra:
            receipt.update(extra)
        (self.archive_dir / '20261027T154223.145772Z.tar.receipt.json').write_text(
            json.dumps(receipt, indent=2) + '\n', encoding='utf-8')

    def _write_launchd(self):
        plist = {
            'Label': 'com.local.work-agent.studio-snapshot',
            'ProgramArguments': ['/usr/bin/python3',
                                 str(self.releases_root / 'be0d7cac5278'
                                     / AUDIT.SNAPSHOT_REL)],
            'RunAtLoad': True,
        }
        (self.launchd_dir / 'com.local.work-agent.studio-snapshot.plist').write_bytes(
            plistlib.dumps(plist))
        # ⚠⚠⚥ **同名但不是那支脚本**（⚠ 那是【拉取】）⇒ ⇒ 不许被认成备份调度
        other = {
            'Label': 'com.local.work-agent.studio-pull-backup',
            'ProgramArguments': ['/bin/bash',
                                 str(self.releases_root / 'be0d7cac5278'
                                     / 'ops/studio/pull-backups.sh')],
        }
        (self.launchd_dir / 'com.local.work-agent.studio-pull-backup.plist').write_bytes(
            plistlib.dumps(other))

    def audit(self, **kwargs):
        params = dict(root=self.root, home=self.home,
                      archive_dir=self.archive_dir,
                      releases_root=self.releases_root,
                      launchd_dir=self.launchd_dir)
        params.update(kwargs)
        return AUDIT.audit(**params)

    def cleanup(self):
        shutil.rmtree(self.tmp, ignore_errors=True)


class WhitelistParsing(unittest.TestCase):
    """⚠ 白名单必须按【AST】读（⚠ §5.65 的坑）。"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa78-wl-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write(self, text, name='snapshot.py'):
        target = self.tmp / name
        target.write_text(text, encoding='utf-8')
        return target

    def test_the_home_slash_list_is_read(self):
        path = self._write(source_with_items(['a/b', 'c/d']))
        self.assertEqual(AUDIT.whitelist_from_source(path), ['a/b', 'c/d'])

    def test_an_unrecognised_shape_is_undetermined_not_empty(self):
        path = self._write('x = ["a", "b"]\n')
        self.assertIsNone(AUDIT.whitelist_from_source(path))

    def test_a_missing_file_is_undetermined(self):
        self.assertIsNone(AUDIT.whitelist_from_source(self.tmp / 'nope.py'))

    def test_broken_syntax_is_undetermined(self):
        path = self._write('def (:\n')
        self.assertIsNone(AUDIT.whitelist_from_source(path))

    def test_a_docstring_that_looks_like_the_shape_is_not_counted(self):
        text = ('"""selected = [home / \'ghost/item\']"""\n'
                'x = 1\n')
        path = self._write(text)
        self.assertIsNone(AUDIT.whitelist_from_source(path))

    def test_a_comment_that_looks_like_the_shape_is_not_counted(self):
        text = "# selected = [home / 'ghost/item']\n" + source_with_items(['a/b'])
        path = self._write(text)
        self.assertEqual(AUDIT.whitelist_from_source(path), ['a/b'])

    def test_a_non_string_element_makes_the_shape_unrecognised(self):
        text = ('selected = [home / "a", home / SOME_VAR]\n')
        path = self._write(text)
        self.assertIsNone(AUDIT.whitelist_from_source(path))

    def test_the_list_must_be_a_literal_not_a_comprehension(self):
        text = 'selected = [home / x for x in y]\n'
        path = self._write(text)
        self.assertIsNone(AUDIT.whitelist_from_source(path))


class SchedulerDiscovery(unittest.TestCase):
    """⚠ 「名字不等于东西」（⚠ 按脚本 basename 认）。"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa78-sched-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _plist(self, name, arguments):
        data = {'Label': name, 'ProgramArguments': arguments}
        (self.tmp / (name + '.plist')).write_bytes(plistlib.dumps(data))

    def test_a_job_pointing_at_the_snapshot_script_is_found(self):
        self._plist('com.x.snapshot', ['/usr/bin/python3', '/r/ops/studio/snapshot.py'])
        jobs = AUDIT.find_snapshot_jobs(self.tmp)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]['script_path'], '/r/ops/studio/snapshot.py')

    def test_a_pull_job_is_not_a_snapshot_job(self):
        self._plist('com.x.pull', ['/bin/bash', '/r/ops/studio/pull-backups.sh'])
        jobs = AUDIT.find_snapshot_jobs(self.tmp)
        self.assertEqual(jobs, [])

    def test_an_unreadable_directory_is_undetermined_not_zero(self):
        self.assertIsNone(AUDIT.find_snapshot_jobs(self.tmp / 'nope'))

    def test_a_corrupt_plist_does_not_break_the_scan(self):
        (self.tmp / 'broken.plist').write_bytes(b'not a plist at all')
        self._plist('com.x.snapshot', ['/usr/bin/python3', '/r/ops/studio/snapshot.py'])
        jobs = AUDIT.find_snapshot_jobs(self.tmp)
        self.assertEqual(len(jobs), 1)

    def test_no_matching_job_is_a_definite_zero(self):
        self._plist('com.x.other', ['/bin/bash', '/r/ops/studio/health.py'])
        jobs = AUDIT.find_snapshot_jobs(self.tmp)
        self.assertEqual(jobs, [])


class ItemStateAndCoverage(unittest.TestCase):
    """⚠ 「读不到」≠「不在」；⚠ 且【不存在】不许被算成「没备下来」。"""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa78-cov-'))
        self.home = self.tmp / 'home'
        self.home.mkdir(parents=True, exist_ok=True)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_a_present_file_is_present(self):
        target = self.home / 'a.txt'
        target.write_text('x', encoding='utf-8')
        state, is_dir = AUDIT.item_state(self.home, 'a.txt')
        self.assertEqual(state, 'present')
        self.assertIs(is_dir, False)

    def test_a_present_directory_is_present_and_marked(self):
        (self.home / 'd').mkdir()
        state, is_dir = AUDIT.item_state(self.home, 'd')
        self.assertEqual(state, 'present')
        self.assertIs(is_dir, True)

    def test_a_missing_item_is_absent(self):
        state, _ = AUDIT.item_state(self.home, 'nope.txt')
        self.assertEqual(state, 'absent')

    def test_an_unreadable_item_is_undetermined(self):
        (self.home / 'plain.txt').write_text('x', encoding='utf-8')
        state, _ = AUDIT.item_state(self.home, 'plain.txt/child')
        self.assertEqual(state, 'undetermined')

    def test_a_present_item_that_is_in_the_archive_is_covered(self):
        (self.home / 'a.txt').write_text('x', encoding='utf-8')
        record = AUDIT.coverage_for(['a.txt'], self.home, {'a.txt'})
        self.assertEqual(record['covered'], ['a.txt'])
        self.assertEqual(record['uncovered'], [])

    def test_a_present_item_missing_from_the_archive_is_uncovered(self):
        (self.home / 'a.txt').write_text('x', encoding='utf-8')
        record = AUDIT.coverage_for(['a.txt'], self.home, {'other.txt'})
        self.assertEqual(record['uncovered'], ['a.txt'])
        self.assertEqual(record['covered'], [])

    def test_an_absent_item_is_never_counted_as_uncovered(self):
        """⚠⚠⚥⚠▣ **⚠ 本波修掉的那个假读数** —— ⚠ 一个【压根不存在】的路径
        ⚠ 是【被跳过】，⚠ **不是【存在却没备】** ⇒ ⇒ 两者混在一起是假读数。"""
        record = AUDIT.coverage_for(['nope.txt'], self.home, set())
        self.assertEqual(record['absent'], ['nope.txt'])
        self.assertEqual(record['uncovered'], [])
        self.assertEqual(record['uncovered_item_count'], 0)

    def test_a_directory_item_is_covered_by_its_members(self):
        """⚠⚠⚥⚠▣ **⚠ 目录项只认【它自己下面】的成员** ——
        ⚠ ⚠⚠⚥⚠▣ **⚠ 同前缀的兄弟路径不许被算进来**（⚠ `d` 与 `data.txt`）
        ⚠ ⇒ ⇒ **⇒ 那个分隔符是承重的**（⚠ 少了它 ⇒ ⇒ 「d」会吃掉「data.txt」）。
        """
        (self.home / 'd').mkdir()
        record = AUDIT.coverage_for(
            ['d'], self.home, {'d/one.py', 'd/two.py', 'data.txt'})
        self.assertEqual(record['covered'], ['d'])
        self.assertEqual(record['covered_file_count'], 2)

    def test_a_sibling_with_the_same_prefix_is_not_covered(self):
        """⚠⚠⚥⚠▣ **⚠ 本波顺手钉住的一个洞类** ——
        ⚠ 目录型白名单项若不加分隔符 ⇒ ⇒ **同前缀的兄弟目录会被算进来**
        ⚠ （⚠ 真机上的 `ops/studio` 与 `ops/studio-old` 就是这种关系）。
        """
        (self.home / 'ops').mkdir()
        (self.home / 'ops' / 'studio').mkdir()
        (self.home / 'ops' / 'studio-old').mkdir()
        record = AUDIT.coverage_for(
            ['ops/studio'], self.home,
            {'ops/studio/a.py', 'ops/studio-old/b.py'})
        self.assertEqual(record['covered_file_count'], 1)

    def test_an_unreadable_archive_makes_coverage_undetermined_not_false(self):
        """⚠⚠⚥⚠▣ **⚠ 归档读不到 ⇒ 「备到了没有」不可判**（⚠ 不许折成「已覆盖」）。"""
        (self.home / 'a.txt').write_text('x', encoding='utf-8')
        record = AUDIT.coverage_for(['a.txt'], self.home, None)
        self.assertEqual(record['covered'], [])
        self.assertEqual(record['uncovered'], [])
        self.assertEqual(record['coverage_undetermined'], ['a.txt'])
        self.assertEqual(record['coverage_undetermined_count'], 1)


class ArchiveStatsAndReceipt(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='wa78-arch-'))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_archives_are_counted_and_days_are_distinguished(self):
        for name in ('20261026T191505.361544Z.tar.gz',
                     '20261025T191504.080326Z.tar.gz',
                     '20261024T191503.424845Z.tar.gz'):
            (self.tmp / name).write_bytes(b'x')
        stats = AUDIT.archive_stats(self.tmp)
        self.assertEqual(stats['archives_total'], 3)
        self.assertEqual(stats['distinct_days'], 3)

    def test_same_second_burst_is_detected(self):
        for name in ('20261027T154222.340283Z.tar.gz',
                     '20261027T154222.745712Z.tar.gz',
                     '20261027T154223.145772Z.tar.gz'):
            (self.tmp / name).write_bytes(b'x')
        stats = AUDIT.archive_stats(self.tmp)
        self.assertEqual(stats['same_second_burst_max'], 2)
        self.assertEqual(stats['distinct_days'], 1)

    def test_an_unreadable_directory_is_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 目录【不存在】≠「0 份归档」** ⇒ ⇒ 不可判。"""
        stats = AUDIT.archive_stats(self.tmp / 'nope')
        self.assertIsNone(stats['archives_total'])
        self.assertIsNone(stats['distinct_days'])
        self.assertIs(stats['archives_dir_present'], False)

    def test_an_empty_archive_directory_is_a_definite_zero(self):
        """⚠⚠⚥ **⚠ 目录【在】但里面没有 ⇒ ⇒ 那才是 0**（⚠ 与上面那条是两件事）。"""
        stats = AUDIT.archive_stats(self.tmp)
        self.assertEqual(stats['archives_total'], 0)
        self.assertIs(stats['archives_dir_present'], True)

    def test_the_receipt_fields_are_listed(self):
        (self.tmp / 'a.tar.receipt.json').write_text(
            json.dumps({'archive': 'a.tar', 'sha256': '0' * 64, 'scope': 's'}),
            encoding='utf-8')
        receipt = AUDIT.receipt_fields(self.tmp)
        self.assertEqual(receipt['fields'], ['archive', 'scope', 'sha256'])
        self.assertEqual(receipt['field_count'], 3)

    def test_a_three_string_receipt_declares_no_coverage(self):
        (self.tmp / 'a.tar.receipt.json').write_text(
            json.dumps({'archive': 'a.tar', 'sha256': '0' * 64, 'scope': 's'}),
            encoding='utf-8')
        self.assertIs(AUDIT.receipt_fields(self.tmp)['coverage_self_contained'], False)

    def test_a_receipt_with_a_count_declares_coverage(self):
        (self.tmp / 'a.tar.receipt.json').write_text(
            json.dumps({'archive': 'a.tar', 'archived_files': 26}),
            encoding='utf-8')
        self.assertIs(AUDIT.receipt_fields(self.tmp)['coverage_self_contained'], True)

    def test_a_receipt_with_a_path_list_declares_coverage(self):
        (self.tmp / 'a.tar.receipt.json').write_text(
            json.dumps({'archive': 'a.tar', 'files': ['a', 'b']}), encoding='utf-8')
        self.assertIs(AUDIT.receipt_fields(self.tmp)['coverage_self_contained'], True)

    def test_a_missing_receipt_is_undetermined(self):
        self.assertIsNone(AUDIT.receipt_fields(self.tmp))


class AuditEndToEnd(unittest.TestCase):
    """⚠ hermetic 端到端（⚠ 全部路径可注入）。"""

    def setUp(self):
        self.fx = Fixture()

    def tearDown(self):
        self.fx.cleanup()

    def test_the_mechanism_is_resolved_from_the_launchd_job(self):
        data = self.fx.audit()
        self.assertIsNotNone(data['mechanism']['source_path'])
        self.assertTrue(data['mechanism']['source_path'].endswith('snapshot.py'))
        self.assertEqual(data['summary']['scheduler_found'], 1)

    def test_the_repo_whitelist_is_read_from_the_injected_root(self):
        data = self.fx.audit()
        self.assertEqual(data['repo']['whitelist_count'], 12)

    def test_the_deployed_version_is_named_and_its_shortfall_listed(self):
        data = self.fx.audit()
        record = data['deployed'][0]
        self.assertEqual(record['release_id'], 'be0d7cac5278')
        self.assertEqual(record['whitelist_count'], 8)
        self.assertIn('Library/Application Support/Cursor/User/settings.json',
                      record['missing_vs_repo'])

    def test_the_silent_loss_is_the_file_the_old_version_would_drop(self):
        """⚠⚠⚥⚠▣ **⚠ 本波那个数** —— ⚠ 换成旧版机制 ⇒ ⇒
        ⚠ 【静默少备】哪个文件（⚠ 而归档文件数会【悄悄少一个】）。"""
        data = self.fx.audit()
        record = data['deployed'][0]
        self.assertEqual(record['silent_loss_files'],
                         ['Library/Application Support/Cursor/User/settings.json'])
        self.assertEqual(record['silent_loss_file_count'], 1)
        self.assertEqual(data['summary']['max_silent_loss_files'], 1)

    def test_the_coverage_counts_are_reported(self):
        data = self.fx.audit()
        self.assertEqual(data['summary']['covered_count'], 4)
        self.assertEqual(data['summary']['uncovered_count'], 0)
        self.assertEqual(data['summary']['absent_count'], 8)
        self.assertEqual(data['summary']['undetermined_count'], 0)

    def test_the_receipt_is_reported_as_declaring_no_coverage(self):
        data = self.fx.audit()
        self.assertEqual(data['receipt']['field_count'], 3)
        self.assertIs(data['summary']['receipt_declares_coverage'], False)

    def test_without_a_scheduler_the_mechanism_is_undetermined(self):
        empty = self.fx.tmp / 'empty-launchd-2'
        empty.mkdir(exist_ok=True)
        data = self.fx.audit(launchd_dir=str(empty))
        self.assertEqual(data['summary']['scheduler_found'], 0)
        self.assertIsNone(data['mechanism']['source_path'])
        self.assertIsNone(data['summary']['mechanism_whitelist_count'])

    def test_an_unreadable_launchd_dir_makes_the_count_undetermined(self):
        """⚠⚠⚥⚠▣ **⚠ 目录【不存在】≠「0 个 job」** ⇒ ⇒ 不可判。"""
        data = self.fx.audit(launchd_dir=str(self.fx.tmp / 'no-such-dir'))
        self.assertIsNone(data['summary']['scheduler_found'])

    def test_an_empty_launchd_dir_is_a_definite_zero(self):
        """⚠⚠⚥ **⚠ 目录【在】但里面没有 ⇒ ⇒ 那才是 0**（⚠ 与上面那条是两件事）。"""
        empty = self.fx.tmp / 'empty-launchd'
        empty.mkdir(exist_ok=True)
        data = self.fx.audit(launchd_dir=str(empty))
        self.assertEqual(data['summary']['scheduler_found'], 0)
        self.assertIs(data['summary']['launchd_dir_present'], True)

    def test_the_render_does_not_crash(self):
        data = self.fx.audit()
        text = AUDIT.render(data)
        self.assertIn('§5.128', text)
        self.assertIn('静默少备', text)

    def test_the_json_form_is_serialisable(self):
        data = self.fx.audit()
        text = json.dumps(data, ensure_ascii=False, sort_keys=True)
        self.assertIn('backup_scope_audit', text)


class Discipline(unittest.TestCase):
    """⚠ 纪律（⚠ §5.122 只读 ＋ §5.115 POSIX 陷阱 ＋ 不加门禁面）。"""

    def setUp(self):
        self.fx = Fixture()

    def tearDown(self):
        self.fx.cleanup()

    def test_the_audit_writes_nothing(self):
        before = sorted(p.name for p in self.fx.tmp.iterdir())
        self.fx.audit()
        after = sorted(p.name for p in self.fx.tmp.iterdir())
        self.assertEqual(before, after)

    def test_the_archive_is_not_extracted_to_disk(self):
        data = self.fx.audit()
        extracted = [name for name in os.listdir(self.fx.home)
                     if name.endswith('.py') and name.startswith('2026')]
        self.assertEqual(extracted, [])
        self.assertEqual(data['summary']['archived_files'], 5)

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
        self.assertEqual(AUDIT.main([]), 0)

    def test_the_json_output_is_parseable(self):
        import contextlib
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            AUDIT.main(['--json', '--root', str(self.fx.root),
                        '--home', str(self.fx.home),
                        '--archive-dir', str(self.fx.archive_dir),
                        '--releases-root', str(self.fx.releases_root),
                        '--launchd-dir', str(self.fx.launchd_dir)])
        text = buffer.getvalue()
        payload = json.loads(text[text.index('{'):])
        self.assertEqual(payload['audit'], 'backup_scope_audit')


# ══════════════════════════════════════════════════════════════
#  ⑤ 真仓断言（⚠ 那才是 CI 上的真闸）
# ══════════════════════════════════════════════════════════════


class TestRealRepo(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 真仓断言**（⚠ hermetic 夹具之外，⚠ 还要钉住真仓的事实）。

    ⚠⚠⚥ **⚠ 这些断言不许依赖本仓的 .git** ——
    ⚠ **⚠ 变异 harness 的 clone() 故意不带 .git** ⇒ ⇒ 依赖 git 的断言会 exit 128。
    """

    def test_the_repo_snapshot_script_has_twelve_whitelist_items(self):
        """⚠⚠⚥ **⚠ 仓内那支备份脚本的白名单是 12 项**（⚠ 判据没偷偷换源）。"""
        items = AUDIT.whitelist_from_source(ROOT / AUDIT.SNAPSHOT_REL)
        self.assertIsNotNone(items)
        self.assertEqual(len(items), 12)

    def test_the_repo_whitelist_covers_the_dotfiles_and_the_working_tree(self):
        """⚠⚠⚥⚠▣ **⚠ 白名单同时覆盖【dotfiles】和【仓内工作树】**（⚠ 本波那个洞）。"""
        items = AUDIT.whitelist_from_source(ROOT / AUDIT.SNAPSHOT_REL)
        self.assertIn('.config/work-agent/env.zsh', items)
        self.assertIn('.config/starship.toml', items)
        self.assertIn('Project/work-agent/ops/studio', items)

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
        self.assertIn('### 5.128', text)
        self.assertIn('backup_scope_audit', text)
        agents = ROOT / 'AGENTS.md'
        with io.open(agents, encoding='utf-8') as fh:
            atext = fh.read()
        # W-E3（2026-12-10）：锚点存在性改读演变史索引（AGENTS.md 回归纯契约本体）
        index = ROOT / '.omo' / 'plans' / 'evolution-index.md'
        with io.open(index, encoding='utf-8') as fh:
            etext = fh.read()
        self.assertIn('§5.128', etext)
        self.assertIn('tests/test_backup_scope_audit.py', atext)
        self.assertIn('tests.test_backup_scope_audit', atext)


if __name__ == '__main__':
    unittest.main()
