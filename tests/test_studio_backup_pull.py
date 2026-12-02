"""备份链离线回归：所有业务文件与工具替身均在临时目录。"""
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from _bounded_read import run_bounded


class BackupPull(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.root = self.base / 'backups'
        self.root.mkdir(mode=0o750)
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        self.log = self.base / 'calls'
        fake = self.bin / 'rsync'
        fake.write_text('#!' + sys.executable + '\nimport os,sys,json\n'
                        'open(os.environ["CALL_LOG"],"w").write(json.dumps(sys.argv[1:]))\n'
                        'if os.environ.get("FAKE_ORPHAN"): open(os.path.join(sys.argv[-1],"orphan.tar.gz"),"wb").write(b"partial")\n'
                        'sys.exit(int(os.environ.get("FAKE_FAIL","0")))\n')
        fake.chmod(0o700)
        self.env = dict(os.environ, PATH=str(self.bin) + ':' + os.environ['PATH'],
                        CALL_LOG=str(self.log), WORK_AGENT_STUDIO_BACKUP_ROOT=str(self.root))

    def package(self, name='20261107T000000.000000Z.tar.gz', content=b'archive'):
        archive = self.root / name
        archive.write_bytes(content)
        receipt = archive.with_suffix('.receipt.json')
        receipt.write_text(json.dumps({'archive': name, 'sha256': hashlib.sha256(content).hexdigest()}))
        return archive, receipt

    def run_cli(self, *args, **env):
        return run_bounded(['bash', str(ROOT / 'ops/studio/pull-backups.sh'), *args],
                           timeout=15, env=dict(self.env, **env))

    def test_verify_only_has_zero_business_writes_or_network(self):
        self.package()
        before = {p.name: (p.read_bytes(), p.stat().st_mode, p.stat().st_mtime_ns) for p in self.root.iterdir()}
        mode = self.root.stat().st_mode
        result = self.run_cli('--verify-only', '--root', str(self.root))
        self.assertEqual(result['returncode'], 0, result)
        self.assertFalse(self.log.exists(), 'verify-only invoked rsync')
        self.assertEqual(before, {p.name: (p.read_bytes(), p.stat().st_mode, p.stat().st_mtime_ns) for p in self.root.iterdir()})
        self.assertEqual(mode, self.root.stat().st_mode)
        self.assertEqual(json.loads(result['stdout'])['verified_archive_count'], 1)

    def test_sync_never_adjudicates_restore_or_physical_host(self):
        self.package()
        result = self.run_cli()
        self.assertEqual(result['returncode'], 0, result)
        record = json.loads((self.root / 'last-sync.json').read_text())
        self.assertNotIn('restore_drill', record)
        self.assertFalse(record['restore_validation_performed'])
        self.assertEqual(record['physical_failure_domain'], 'UNPROVEN')
        args = json.loads(self.log.read_text())
        self.assertIn('--ignore-existing', args)
        self.assertIn('StrictHostKeyChecking=yes', args[args.index('-e') + 1])
        self.assertIn('UpdateHostKeys=no', args[args.index('-e') + 1])

    def test_archive_symlink_is_rejected(self):
        archive, receipt = self.package()
        external = self.base / 'outside'
        archive.rename(external)
        archive.symlink_to(external)
        result = self.run_cli('--verify-only', '--root', str(self.root))
        self.assertNotEqual(result['returncode'], 0, result)
        self.assertFalse((self.root / 'last-sync.json').exists())

    def helper(self):
        spec = importlib.util.spec_from_file_location('backup_pull_test', ROOT / 'ops/studio/backup_pull.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_three_legacy_writer_packages(self):
        for number in range(3):
            self.package('20261107T00000%d.000000Z.tar.gz' % number)
        result = self.run_cli('--verify-only', '--root', str(self.root))
        self.assertEqual(result['returncode'], 0, result)
        self.assertEqual(json.loads(result['stdout'])['verified_archive_count'], 3)

    def test_validation_rejects_incomplete_and_bad_packages(self):
        for defect in ['empty', 'archive_only', 'receipt_only', 'bad_hash', 'bad_json',
                       'unsafe_name', 'absolute_name', 'duplicate', 'oversize', 'receipt_link',
                       'receipt_fifo', 'archive_fifo', 'archive_directory', 'empty_receipt']:
            with self.subTest(defect=defect):
                self.root = self.base / defect
                self.root.mkdir()
                self.env['WORK_AGENT_STUDIO_BACKUP_ROOT'] = str(self.root)
                if defect != 'empty':
                    archive, receipt = self.package()
                    if defect == 'archive_only':
                        receipt.unlink()
                    elif defect == 'receipt_only':
                        archive.unlink()
                    elif defect == 'bad_hash':
                        archive.write_bytes(b'corrupt')
                    elif defect == 'bad_json':
                        receipt.write_text('{')
                    elif defect in ('unsafe_name', 'absolute_name'):
                        value = json.loads(receipt.read_text())
                        value['archive'] = '../outside.tar.gz' if defect == 'unsafe_name' else '/outside.tar.gz'
                        receipt.write_text(json.dumps(value))
                    elif defect == 'duplicate':
                        (self.root / 'other.receipt.json').write_text(receipt.read_text())
                    elif defect == 'oversize':
                        receipt.write_bytes(b' ' * 65537)
                    elif defect == 'receipt_link':
                        outside = self.base / 'external-receipt'
                        receipt.rename(outside)
                        receipt.symlink_to(outside)
                    elif defect in ('receipt_fifo', 'archive_fifo'):
                        path = receipt if defect == 'receipt_fifo' else archive
                        path.unlink()
                        os.mkfifo(path)
                    elif defect == 'archive_directory':
                        archive.unlink()
                        archive.mkdir()
                    elif defect == 'empty_receipt':
                        receipt.write_bytes(b'')
                result = self.run_cli('--verify-only', '--root', str(self.root))
                self.assertNotEqual(result['returncode'], 0, result)
                report = json.loads(result['stdout'])
                self.assertEqual(report['status'], 'FAILED')
                self.assertNotIn('verified_archive_count', report)
                self.assertFalse(self.log.exists())
                self.assertFalse((self.root / 'last-sync.json').exists())

    def test_failed_transfer_preserves_old_receipt_and_permissions(self):
        self.package()
        previous = self.root / 'last-sync.json'
        previous.write_text('{"restore_drill":"PASS","legacy":true}')
        previous.chmod(0o640)
        before = previous.stat()
        result = self.run_cli(FAKE_FAIL='23')
        self.assertNotEqual(result['returncode'], 0)
        self.assertEqual(previous.read_text(), '{"restore_drill":"PASS","legacy":true}')
        self.assertEqual(before.st_mtime_ns, previous.stat().st_mtime_ns)
        self.assertEqual(before.st_mode, previous.stat().st_mode)

    def test_invalid_previous_state_is_rejected_before_transfer(self):
        self.package()
        previous = self.root / 'last-sync.json'
        for defect in ('malformed', 'symlink', 'fifo', 'directory', 'oversize'):
            with self.subTest(defect=defect):
                if previous.is_dir():
                    previous.rmdir()
                elif previous.exists() or previous.is_symlink():
                    previous.unlink()
                if defect == 'malformed':
                    previous.write_text('{')
                elif defect == 'symlink':
                    previous.symlink_to(self.base / 'outside')
                elif defect == 'fifo':
                    os.mkfifo(previous)
                elif defect == 'directory':
                    previous.mkdir()
                else:
                    previous.write_bytes(b' ' * 65537)
                result = self.run_cli()
                self.assertNotEqual(result['returncode'], 0, result)
                self.assertFalse(self.log.exists())

    def test_atomic_success_is_private_and_preserves_other_metadata(self):
        archive, receipt = self.package()
        previous = self.root / 'last-sync.json'
        previous.write_text('{"legacy":true}')
        old_inode = previous.stat().st_ino
        original = [(path, path.stat().st_mode, path.stat().st_mtime_ns) for path in (archive, receipt, self.root)]
        result = self.run_cli()
        self.assertEqual(result['returncode'], 0, result)
        self.assertNotEqual(old_inode, previous.stat().st_ino)
        self.assertEqual(previous.stat().st_mode & 0o777, 0o600)
        for path, mode, modified in original:
            self.assertEqual(path.stat().st_mode, mode)
            if path != self.root:
                self.assertEqual(path.stat().st_mtime_ns, modified)
        self.assertFalse(list(self.root.glob('.last-sync-*')))
        args = json.loads(self.log.read_text())
        for option in ['--ignore-existing', '--no-perms', '--no-owner', '--no-group',
                       '--omit-dir-times', '--include=/*.tar.gz', '--include=/*.receipt.json', '--exclude=*']:
            self.assertIn(option, args)
        self.assertFalse(any('delete' in arg or 'prune' in arg for arg in args))
        self.assertEqual(args[-2], 'studio:.local/share/work-agent/config-snapshots/')

    def test_atomic_failure_does_not_truncate_old_receipt(self):
        self.package()
        previous = self.root / 'last-sync.json'
        previous.write_bytes(b'{"legacy":true}')
        helper = self.helper()
        directory = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            with patch.object(helper.os, 'replace', side_effect=OSError('fixture')):
                with self.assertRaises(OSError):
                    helper.atomic_receipt(str(self.root), directory, {'new': True})
        finally:
            os.close(directory)
        self.assertEqual(previous.read_bytes(), b'{"legacy":true}')
        self.assertFalse(list(self.root.glob('.last-sync-*')))

    def test_archive_hash_is_streamed(self):
        self.package(content=b'x' * (3 * 1024 * 1024))
        helper = self.helper()
        original = hashlib.sha256
        sizes = []
        class Digest:
            def __init__(self):
                self.value = original()
            def update(self, chunk):
                sizes.append(len(chunk))
                self.value.update(chunk)
            def hexdigest(self):
                return self.value.hexdigest()
        directory = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            with patch.object(Path, 'read_bytes', side_effect=AssertionError('unbounded read')), patch.object(helper.hashlib, 'sha256', Digest):
                result = helper.validate(directory)
        finally:
            os.close(directory)
        self.assertEqual(result['verified_archive_count'], 1)
        self.assertGreater(len(sizes), 1)
        self.assertLessEqual(max(sizes), helper.READ_CHUNK)

    def test_existing_root_symlink_and_missing_verify_root_are_rejected(self):
        self.package()
        alias = self.base / 'alias'
        alias.symlink_to(self.root, target_is_directory=True)
        for path in (alias, self.base / 'absent'):
            result = self.run_cli('--verify-only', '--root', str(path))
            self.assertNotEqual(result['returncode'], 0, result)
        self.assertFalse((self.base / 'absent').exists())
        self.assertFalse(self.log.exists())

    def test_verification_process_timeout_is_failure_without_partial_success(self):
        helper = self.helper()
        def delayed(argv, **kwargs):
            return run_bounded([sys.executable, '-c', 'import time; time.sleep(10)'], timeout=0.05)
        with patch.object(helper, 'run_bounded', delayed), patch('sys.stdout') as output:
            self.assertEqual(helper.main(['--verify-only', '--root', str(self.root)]), 1)
        self.assertIn('VALIDATION_TIMEOUT', str(output.write.call_args_list))
        self.assertFalse((self.root / 'last-sync.json').exists())

    def test_failed_preflight_keeps_corrupt_package_and_old_success(self):
        first, _ = self.package()
        self.package('20261107T000001.000000Z.tar.gz')
        first.write_bytes(b'corrupt')
        previous = self.root / 'last-sync.json'
        previous.write_bytes(b'{"legacy":"previous-success"}')
        result = self.run_cli()
        self.assertNotEqual(result['returncode'], 0, result)
        self.assertEqual(json.loads(result['stdout'])['error'], 'BACKUP_DIGEST_MISMATCH')
        self.assertNotIn('verified_archive_count', result['stdout'])
        self.assertEqual(previous.read_bytes(), b'{"legacy":"previous-success"}')
        self.assertEqual(first.read_bytes(), b'corrupt')
        self.assertFalse(self.log.exists())

    def test_new_sync_root_is_private_even_under_permissive_umask(self):
        new_root = self.base / 'new-root'
        result = self.run_cli(WORK_AGENT_STUDIO_BACKUP_ROOT=str(new_root))
        self.assertNotEqual(result['returncode'], 0)  # 假传输没有生成包，不能冒充成功。
        self.assertEqual(new_root.stat().st_mode & 0o777, 0o700)
        self.assertFalse((new_root / 'last-sync.json').exists())

    def test_atomic_failure_on_fsync_preserves_previous_success(self):
        previous = self.root / 'last-sync.json'
        previous.write_bytes(b'{"legacy":true}')
        helper = self.helper()
        directory = os.open(self.root, os.O_RDONLY | os.O_DIRECTORY)
        try:
            with patch.object(helper.os, 'fsync', side_effect=OSError('fixture')):
                with self.assertRaises(OSError):
                    helper.atomic_receipt(str(self.root), directory, {'new': True})
        finally:
            os.close(directory)
        self.assertEqual(previous.read_bytes(), b'{"legacy":true}')
        self.assertFalse(list(self.root.glob('.last-sync-*')))

    def test_unsafe_targets_are_rejected_before_root_creation(self):
        for target in ('-oProxyCommand=bad', 'studio host', 'studio\nother', 'user@host:22',
                       'host;echo', 'host$(command)', 'user@@host', ''):
            with self.subTest(target=target):
                path = self.base / 'must-not-create'
                result = self.run_cli(WORK_AGENT_STUDIO_SSH=target,
                                      WORK_AGENT_STUDIO_BACKUP_ROOT=str(path))
                self.assertNotEqual(result['returncode'], 0, result)
                self.assertFalse(path.exists())
                self.assertFalse(self.log.exists())

    def test_valid_user_host_target_is_passed_as_one_argument(self):
        self.package()
        result = self.run_cli(WORK_AGENT_STUDIO_SSH='backup@studio.example')
        self.assertEqual(result['returncode'], 0, result)
        args = json.loads(self.log.read_text())
        self.assertEqual(args[-2], 'backup@studio.example:.local/share/work-agent/config-snapshots/')
        self.assertIn('BatchMode=yes', args[args.index('-e') + 1])
        self.assertIn('ConnectTimeout=12', args[args.index('-e') + 1])

    def test_health_reader_rejects_special_files_and_caps_input(self):
        sys.path.insert(0, str(ROOT / 'ops/studio'))
        spec = importlib.util.spec_from_file_location('backup_health_special', ROOT / 'ops/studio/health.py')
        health = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(health)
        path = self.base / 'health-receipt'
        for shape in ('oversize', 'link', 'fifo', 'directory'):
            with self.subTest(shape=shape):
                if path.is_dir():
                    path.rmdir()
                elif path.exists() or path.is_symlink():
                    path.unlink()
                if shape == 'oversize':
                    path.write_bytes(b' ' * 65537)
                elif shape == 'link':
                    path.symlink_to(self.base / 'absent')
                elif shape == 'fifo':
                    os.mkfifo(path)
                else:
                    path.mkdir()
                result = health.backup_status(path)
                self.assertIn(result['status'], ('INVALID_BACKUP_RECEIPT', 'UNREADABLE_BACKUP_RECEIPT'))
                self.assertEqual(result['restore_drill'], 'UNKNOWN')
        self.assertEqual(health.backup_status(path, runner=lambda *a: (None, None))['status'],
                         'UNREADABLE_OR_TIMEOUT_BACKUP_RECEIPT')

    def test_health_main_survives_bad_receipt_without_http_or_pmset(self):
        sys.path.insert(0, str(ROOT / 'ops/studio'))
        spec = importlib.util.spec_from_file_location('backup_health_main', ROOT / 'ops/studio/health.py')
        health = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(health)
        receipt = self.base / '.local/share/work-agent/second-host-backup.json'
        receipt.parent.mkdir(parents=True)
        receipt.write_text('{malformed')
        state = self.base / 'health-state'
        disk = type('Disk', (), {'free': 60, 'total': 100})()
        opener = type('Opener', (), {'open': lambda *a, **k: (_ for _ in ()).throw(OSError('fixture'))})()
        original_runner = health._run_bounded
        def runner(argv, timeout):
            self.assertNotEqual(argv[0], '/usr/bin/pmset', 'real pmset path must be mocked')
            return original_runner(argv, timeout)
        def no_pmset(argv, timeout):
            if argv[0] == '/usr/bin/pmset':
                return b'fixture power', b''
            return runner(argv, timeout)
        with patch.object(health.Path, 'home', return_value=self.base), patch.dict(os.environ, {'WORK_AGENT_STATE_ROOT': str(state)}), patch.object(health.shutil, 'disk_usage', return_value=disk), patch.object(health.urllib.request, 'build_opener', return_value=opener), patch.object(health, '_run_bounded', side_effect=no_pmset), patch('sys.stdout'):
            self.assertEqual(health.main(), 0)
        result = json.loads((state / 'health-latest.json').read_text())
        self.assertEqual(result['data']['status'], 'INVALID_BACKUP_RECEIPT')
        self.assertEqual(result['data']['restore_drill'], 'UNKNOWN')

    def test_post_transfer_validation_failure_keeps_previous_receipt(self):
        self.package()
        previous = self.root / 'last-sync.json'
        previous.write_bytes(b'{"legacy":true}')
        result = self.run_cli(FAKE_ORPHAN='1')
        self.assertNotEqual(result['returncode'], 0, result)
        self.assertEqual(previous.read_bytes(), b'{"legacy":true}')
        self.assertTrue((self.root / 'orphan.tar.gz').exists())
        self.assertNotIn('verified_archive_count', result['stdout'])

    def test_health_receipt_is_only_a_self_report(self):
        sys.path.insert(0, str(ROOT / 'ops/studio'))
        spec = importlib.util.spec_from_file_location('backup_health_test', ROOT / 'ops/studio/health.py')
        health = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(health)
        function = getattr(health, 'backup_status', None)
        self.assertTrue(callable(function), 'bounded isolated backup receipt reader missing')
        path = self.base / 'health-receipt.json'
        now = dt.datetime(2026, 11, 7, tzinfo=dt.timezone.utc)
        for payload, expected in [
            ({'observed_at': now.isoformat()}, 'RECENT_BACKUP_RECEIPT_UNVERIFIED'),
            ({'observed_at': 'bad'}, 'INVALID_BACKUP_TIME'),
            ({'observed_at': '2026-11-08T00:00:00+00:00'}, 'FUTURE_BACKUP_RECEIPT'),
            ({'observed_at': '2026-11-01T00:00:00+00:00'}, 'STALE_CONFIG_BACKUP'),
            ({'observed_at': '2026-11-07T00:00:00'}, 'INVALID_BACKUP_TIME'),
            ({}, 'INVALID_BACKUP_TIME'),
        ]:
            with self.subTest(payload=payload):
                path.write_text(json.dumps(payload))
                result = function(path, now=now)
                self.assertEqual(result['status'], expected, result)
                self.assertEqual(result['restore_drill'], 'UNKNOWN')
                self.assertNotIn('SECOND_HOST_CONFIG_VERIFIED', json.dumps(result))
        path.write_text('{')
        self.assertEqual(function(path, now=now)['status'], 'INVALID_BACKUP_RECEIPT')
        path.unlink()
        self.assertEqual(function(path, now=now)['restore_drill'], 'UNKNOWN')

    def test_empty_environment_root_falls_back_to_default_in_temporary_home(self):
        home = self.base / 'home'
        home.mkdir()
        result = run_bounded(
            ['bash', str(ROOT / 'ops/studio/pull-backups.sh')],
            timeout=15, cwd=str(self.base),
            env=dict(self.env, HOME=str(home), WORK_AGENT_STUDIO_BACKUP_ROOT=''))
        expected = home / 'Backups/studio-work-agent'
        self.assertTrue(expected.is_dir(), result)
        args = json.loads(self.log.read_text())
        self.assertEqual(args[-1], str(expected) + '/')
        self.assertNotEqual(result['returncode'], 0)  # 假传输无包，不冒充成功。
        self.assertFalse((self.base / 'last-sync.json').exists())

    def test_explicit_empty_root_is_rejected_before_transfer_in_temporary_cwd(self):
        result = run_bounded(
            ['bash', str(ROOT / 'ops/studio/pull-backups.sh'), '--root', ''],
            timeout=15, cwd=str(self.base), env=self.env)
        self.assertNotEqual(result['returncode'], 0, result)
        self.assertFalse(self.log.exists(), 'empty root must not resolve to cwd and transfer')
        self.assertFalse((self.base / 'last-sync.json').exists())

    def test_bad_target_is_rejected_before_transfer(self):
        self.package()
        result = self.run_cli(WORK_AGENT_STUDIO_SSH='studio;touch /tmp/unsafe')
        self.assertNotEqual(result['returncode'], 0, result)
        self.assertFalse(self.log.exists())


if __name__ == '__main__':
    unittest.main()
