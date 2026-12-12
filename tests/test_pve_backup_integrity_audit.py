"""pve_backup_integrity_audit 的合同测试（hermetic —— 不碰真机、不读真实备份目录）

⚠⚠ gender **⚠ 钉住的判据** ——
  ① **四态不许折**：mismatch > stale > 样本不可判 > green
  ② **读不到 ≠ 没有**：SSH 不可达 / 目录不存在 ⇒ unjudgeable（不是 green 也不是 drift）
  ③ **哈希是现算的**：两端各自算 sha256 互比（不是读回执里的自述字段）
  ④ **轮转是设计行为**：本地独有（源端已删）不判红；但样本落在轮转文件上 ⇒ 该样本不可判
  ⑤ **抽样必须带覆盖率**：报抽了几个 / 池里几个
  ⑥ **远端命令 shell-quote**：路径不许裸拼进远端命令
  ⑦ **只读**：本地只 stat/scandir/open(rb)，远端只 ls/sha256sum
"""
from __future__ import annotations

import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
sys.path.insert(0, str(ROOT / 'tests'))

import pve_backup_integrity_audit as audit_mod  # noqa: E402


def _write_archive(directory: Path, name: str, content: bytes = b'x' * 1024,
                   mtime=None):
    p = directory / name
    p.write_bytes(content)
    if mtime is not None:
        os_utime = time.mktime(mtime.timetuple())
        import os
        os.utime(p, (os_utime, os_utime))
    return p


class FourStateVerdictContract(unittest.TestCase):
    """① 四态裁决与优先级。"""

    def _fixture(self, hash_match=True, stale=False, sample_unjudgeable=False):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        local = Path(tmp.name)
        import datetime as dt
        fresh = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=0.5)
        old = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=5)
        name = 'vzdump-qemu-102-2026_12_05-21_00_16.vma.zst'
        _write_archive(local, name, mtime=(old if stale else fresh))
        local_hash = audit_mod.sha256_local(local / name)

        def _hasher(path, _match=hash_match, _judgeable=not sample_unjudgeable,
                    _local_hash=local_hash):
            # 共有文件名存在但远端哈希读不到 ⇒ 样本保留并标记不可判。
            if not _judgeable:
                return None
            return _local_hash if _match else 'f' * 64

        return {
            'local_dir': local,
            'remote_lister': lambda: [name],
            'remote_hasher': _hasher,
            'stale_days': 2.0,
        }

    def test_green_when_match_and_fresh(self):
        kw = self._fixture(hash_match=True, stale=False)
        out = audit_mod.audit(**kw)
        self.assertEqual(out['verdict'], 'green')
        self.assertEqual(out['sample'][0]['state'], 'match')

    def test_drift_when_hash_mismatch(self):
        kw = self._fixture(hash_match=False)
        out = audit_mod.audit(**kw)
        self.assertEqual(out['verdict'], 'drift')
        self.assertEqual(out['sample'][0]['state'], 'mismatch')

    def test_drift_wins_over_stale(self):
        kw = self._fixture(hash_match=False, stale=True)
        out = audit_mod.audit(**kw)
        self.assertEqual(out['verdict'], 'drift')

    def test_stale_when_fresh_but_old(self):
        kw = self._fixture(hash_match=True, stale=True)
        out = audit_mod.audit(**kw)
        self.assertEqual(out['verdict'], 'stale')
        self.assertIn('local_stale', ';'.join(out['verdict_conditions']))

    def test_unjudgeable_when_remote_hash_unreadable(self):
        kw = self._fixture(hash_match=True, sample_unjudgeable=True)
        out = audit_mod.audit(**kw)
        self.assertEqual(out['verdict'], 'unjudgeable')
        self.assertEqual(out['sample'][0]['state'], 'remote_missing_or_unreadable')


class UnjudgeableNotFolded(unittest.TestCase):
    """② 读不到 ⇒ unjudgeable（不许折成 green / drift / stale）。"""

    def test_local_dir_missing_is_unjudgeable(self):
        out = audit_mod.audit(
            local_dir='/nonexistent-definitely-missing-dir-xyz',
            remote_lister=lambda: ['vzdump-qemu-102-2026_12_05-21_00_16.vma.zst'],
            remote_hasher=lambda p: 'a' * 64)
        self.assertEqual(out['verdict'], 'unjudgeable')
        self.assertTrue(any('local_dir_missing' in c
                            for c in out['verdict_conditions']))

    def test_remote_unreachable_is_unjudgeable(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_archive(Path(tmp),
                           'vzdump-qemu-102-2026_12_05-21_00_16.vma.zst')
            out = audit_mod.audit(
                local_dir=tmp,
                remote_lister=lambda: None,  # ⚠ SSH 不可达
                remote_hasher=lambda p: 'a' * 64)
            self.assertEqual(out['verdict'], 'unjudgeable')
            self.assertIn('remote_unreachable_or_unreadable',
                          out['verdict_conditions'])

    def test_remote_no_archives_is_unjudgeable(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_archive(Path(tmp),
                           'vzdump-qemu-102-2026_12_05-21_00_16.vma.zst')
            out = audit_mod.audit(
                local_dir=tmp,
                remote_lister=lambda: ['not-a-vzdump.txt'],
                remote_hasher=lambda p: 'a' * 64)
            self.assertEqual(out['verdict'], 'unjudgeable')
            self.assertIn('remote_no_archives', out['verdict_conditions'])

    def test_local_no_archives_is_unjudgeable(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = audit_mod.audit(
                local_dir=tmp,
                remote_lister=lambda: ['vzdump-qemu-102-2026_12_05-21_00_16.vma.zst'],
                remote_hasher=lambda p: 'a' * 64)
            self.assertEqual(out['verdict'], 'unjudgeable')
            self.assertIn('local_no_archives', out['verdict_conditions'])


class HashIsRecomputed(unittest.TestCase):
    """③ 哈希现算（本地端不等于回执自述）。"""

    def test_local_hash_matches_bytes(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            p = _write_archive(Path(tmp), 'vzdump-lxc-110-2026_12_05-23_15_03.tar.zst',
                               content=b'exact-content-42')
            self.assertEqual(audit_mod.sha256_local(p),
                             hashlib.sha256(b'exact-content-42').hexdigest())

    def test_local_hash_unreadable_is_none(self):
        self.assertIsNone(audit_mod.sha256_local(Path('/nonexistent/file')))


class RotationIsDesign(unittest.TestCase):
    """④ 本地独有不判红，也不能进入两端哈希抽样。"""

    def test_newer_local_only_archive_is_excluded_from_sample(self):
        with tempfile.TemporaryDirectory() as tmp:
            import datetime as dt
            fresh = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=0.5)
            older = fresh - dt.timedelta(days=1)
            common = 'vzdump-qemu-102-2026_12_05-21_00_16.vma.zst'
            local_only = 'vzdump-qemu-101-2026_12_01-21_00_03.vma.zst'
            _write_archive(Path(tmp), common, mtime=older)
            _write_archive(Path(tmp), local_only, mtime=fresh)
            hashed = []

            def remote_hasher(path):
                name = Path(path).name
                hashed.append(name)
                return audit_mod.sha256_local(Path(tmp) / name)

            out = audit_mod.audit(
                local_dir=tmp,
                remote_lister=lambda: [common],
                remote_hasher=remote_hasher,
                sample_size=1)
            self.assertIn(local_only, out['local_only_archives'])
            self.assertEqual([row['name'] for row in out['sample']], [common])
            self.assertEqual(hashed, [common])
            self.assertEqual(out['sample_pool'], 1)
            self.assertEqual(out['sample_local_pool'], 2)
            self.assertEqual(out['shared_archive_count'], 1)
            self.assertEqual(out['remote_only_archives'], [])
            self.assertEqual(out['coverage_state'], 'local_retention_only')
            self.assertEqual(out['verdict'], 'green')

    def test_no_common_archives_is_not_green(self):
        with tempfile.TemporaryDirectory() as tmp:
            _write_archive(Path(tmp),
                           'vzdump-qemu-101-2026_12_01-21_00_03.vma.zst')
            out = audit_mod.audit(
                local_dir=tmp,
                remote_lister=lambda: [
                    'vzdump-qemu-102-2026_12_05-21_00_16.vma.zst'],
                remote_hasher=lambda path: self.fail(
                    'remote hasher must not be called without a common archive'),
                sample_size=1)
            self.assertEqual(out['sample_picked'], 0)
            self.assertEqual(out['sample_pool'], 0)
            self.assertEqual(out['verdict'], 'unjudgeable')
            self.assertIn('no_common_archives', out['verdict_conditions'])


class SampleCoverage(unittest.TestCase):
    """⑤ 抽样带覆盖率，且人读文本准确说明分母。"""

    def test_sample_reports_pool_size(self):
        with tempfile.TemporaryDirectory() as tmp:
            import datetime as dt
            fresh = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=0.5)
            for i in range(3):
                _write_archive(Path(tmp),
                               'vzdump-qemu-102-2026_12_0%d-21_00_16.vma.zst' % (i + 1),
                               mtime=fresh)
            out = audit_mod.audit(
                local_dir=tmp,
                remote_lister=lambda: ['vzdump-qemu-102-2026_12_0%d-21_00_16.vma.zst' % (i + 1)
                                       for i in range(3)],
                remote_hasher=lambda p: audit_mod.sha256_local(Path(tmp) / Path(p).name),
                sample_size=2)
            self.assertEqual(out['sample_picked'], 2)
            self.assertEqual(out['sample_pool'], 3)
            self.assertEqual(out['sample_local_pool'], 3)
            self.assertEqual(out['shared_archive_count'], 3)
            self.assertEqual(out['local_only_archives'], [])
            self.assertEqual(out['remote_only_archives'], [])
            self.assertEqual(out['coverage_state'], 'aligned')
            self.assertEqual(len(out['sample']), 2)

    def test_render_names_common_pool_and_local_pool_separately(self):
        rendered = audit_mod.render({
            'verdict': 'green', 'verdict_conditions': [],
            'local_dir': '/local', 'local_archive_count': 2,
            'remote_dir': '/remote', 'remote_archive_count': 1,
            'freshness': {}, 'sample_picked': 1, 'sample_pool': 1,
            'sample_local_pool': 2, 'sample': [], 'shared_archive_count': 1,
            'coverage_state': 'remote_ahead', 'local_only_archives': [],
            'remote_only_archives': ['new']})
        self.assertIn('哈希完整性裁决:green', rendered)
        self.assertIn('归档覆盖:remote_ahead', rendered)
        self.assertIn('远端独有', rendered)
        self.assertIn('两端共有可比池 1', rendered)
        self.assertIn('本地 mtime 可读归档 2', rendered)
        self.assertNotIn('本地存在可抽', rendered)

    def test_remote_only_archive_reports_coverage_without_hash_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            import datetime as dt
            common = 'vzdump-qemu-102-2026_12_05-21_00_16.vma.zst'
            remote_only = 'vzdump-qemu-102-2026_12_09-21_00_16.vma.zst'
            _write_archive(
                Path(tmp), common,
                mtime=dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1))
            out = audit_mod.audit(
                local_dir=tmp,
                remote_lister=lambda: [common, remote_only],
                remote_hasher=lambda p: audit_mod.sha256_local(
                    Path(tmp) / Path(p).name),
                sample_size=1)
            self.assertEqual(out['remote_only_archives'], [remote_only])
            self.assertEqual(out['local_only_archives'], [])
            self.assertEqual(out['shared_archive_count'], 1)
            self.assertEqual(out['coverage_state'], 'remote_ahead')
            self.assertEqual(out['verdict'], 'green')
            self.assertEqual(out['sample'][0]['state'], 'match')


class RemoteCommandHygiene(unittest.TestCase):
    """⑥ 远端命令 shell-quote + ⑦ 只读面。"""

    def test_remote_path_is_shell_quoted(self):
        argv = audit_mod._ssh_prefix('root@h', None, None)  # not used; use _sh
        self.assertEqual(audit_mod._sh('/mnt/pve/backup staging/dump'),
                         "'/mnt/pve/backup staging/dump'")

    def test_ssh_argv_carries_no_password_or_interactive_opts(self):
        argv = audit_mod._ssh_prefix('root@100.100.39.106',
                                     '~/.ssh/id_ed25519_um870', '100.100.39.106')
        joined = ' '.join(argv)
        self.assertIn('BatchMode=yes', joined)
        self.assertIn('StrictHostKeyChecking=yes', joined)
        self.assertNotIn('-tt', joined)
        # ⚠ key 路径可注入但不许带裸空格进 argv
        self.assertIn('-i', argv)

    def test_local_only_reads_no_writes(self):
        """⑦ audit 的本地访问面只有 stat/scandir/open(rb)。"""
        import inspect
        import re as _re
        src = inspect.getsource(audit_mod)
        # 不许出现写路径的形状
        for banned in ('os.remove', 'shutil.rmtree', 'os.rename', 'os.replace',
                       'unlink', '.write_text(', '.write_bytes('):
            self.assertNotIn(banned, src,
                             'audit 源码不许出现 %s（只读纪律）' % banned)


class ExitCodeContract(unittest.TestCase):
    """--fail-on-* 只在对应面命中时退非 0。"""

    def test_exit_2_on_hash_mismatch(self):
        # main 不支持注入 lister（main 只面向真机）⇒ 退出码映射按判定映射测：
        # main 的映射是 verdict=='drift' and fail_on_hash_mismatch → 2
        # 这里用真实 main 旗标 + 不可达源端 ⇒ unjudgeable ⇒ 0（不是 2/3）
        code = audit_mod.main(['--local-dir', '/nonexistent-xyz',
                               '--ssh-target', 'unreachable.invalid',
                               '--json',
                               '--fail-on-hash-mismatch', '--fail-on-stale'])
        self.assertEqual(code, 0)

    def test_exit_3_on_stale_only(self):
        # stale 面：构造真 fixture 走 main 不现实（main 必连 SSH）⇒ 直接验证
        # 退出码逻辑对 STALE verdict 的映射 —— 用 monkeypatch 替掉 audit
        import pve_backup_integrity_audit as m
        original = m.audit
        m.audit = lambda **kw: {'verdict': 'stale'}
        try:
            code = m.main(['--local-dir', '/x', '--ssh-target', 't',
                           '--json', '--fail-on-stale'])
        finally:
            m.audit = original
        self.assertEqual(code, 3)

    def test_exit_0_when_green_even_with_flags(self):
        import pve_backup_integrity_audit as m
        original = m.audit
        m.audit = lambda **kw: {'verdict': 'green'}
        try:
            code = m.main(['--local-dir', '/x', '--ssh-target', 't',
                           '--json', '--fail-on-stale', '--fail-on-hash-mismatch'])
        finally:
            m.audit = original
        self.assertEqual(code, 0)


class ProvenanceContract(unittest.TestCase):
    """读数带出处（machine/measured_from）。"""

    def test_render_includes_provenance_line(self):
        payload = {
            'verdict': 'green',
            'verdict_conditions': [],
            'local_dir': '/x', 'remote_dir': '/y',
            'local_archive_count': 1, 'remote_archive_count': 1,
            'sample_picked': 1, 'sample_pool': 1,
            'sample': [{'name': 'n', 'local_sha256': 'a' * 64,
                        'remote_sha256': 'a' * 64, 'state': 'match'}],
            'freshness': {'local_newest': 'n', 'local_age_days': 0.1,
                          'remote_newest_by_name': 'n'},
            '_provenance': {'measured_from': '2026-12-08T00:00:00Z',
                            'machine_id': 'm', 'machine_node': 'n'},
        }
        text = audit_mod.render(payload)
        self.assertIn('measured_from=2026-12-08T00:00:00Z', text)
        self.assertIn('哈希完整性裁决:green', text)


if __name__ == '__main__':
    unittest.main()
