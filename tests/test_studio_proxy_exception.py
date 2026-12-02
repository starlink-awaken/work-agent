"""Hermetic own-Tailnet proxy exception; no real HOME, SSH, tunnel or system proxy."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as br

spec = importlib.util.spec_from_file_location('studio_proxy_under_test', ROOT / 'ops/studio/install-proxy.py')
proxy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proxy)

IP = '100.74.244.58'
APP_BIN = '/Applications/Tailscale.app/Contents/MacOS/Tailscale'
BREW_BIN = '/opt/homebrew/bin/tailscale'
ONLINE_SELF = {'BackendState': 'Running', 'Self': {'Online': True, 'TailscaleIPs': [IP]}}
LEGACY = ('export HTTP_PROXY="http://127.0.0.1:7890"\n'
          'export HTTPS_PROXY="http://127.0.0.1:7890"\n'
          'export ALL_PROXY="socks5h://127.0.0.1:7890"\n'
          'export NO_PROXY="localhost,127.0.0.1,::1,.local,.ts.net,192.168.31.167,192.168.31.237"\n'
          'export NODE_USE_ENV_PROXY=1\n'
          'export http_proxy="$HTTP_PROXY" https_proxy="$HTTPS_PROXY"\n'
          'export all_proxy="$ALL_PROXY" no_proxy="$NO_PROXY"\n')
EXPECTED_DEFAULT = LEGACY.replace('192.168.31.237"', '192.168.31.237,192.168.77.103,192.168.77.104,192.168.77.112,192.168.77.109"')


class ProxyException(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        self.env = self.home / '.config/work-agent/proxy.zsh'
        self.env.parent.mkdir(parents=True)
        self.env.write_text(LEGACY)
        self.env.chmod(0o600)

    def api(self, name):
        fn = getattr(proxy, name, None)
        self.assertTrue(callable(fn), 'missing own-Tailnet exception API: ' + name)
        return fn

    @contextlib.contextmanager
    def cli(self, ip=IP, expected=None):
        args = ['install-proxy.py', '--env-only', '--add-self-tailnet-ip', ip,
                '--expected-env-sha256', expected or hashlib.sha256(self.env.read_bytes()).hexdigest()]
        with patch.object(Path, 'home', return_value=self.home), patch.object(sys, 'argv', args), \
                patch.object(proxy.subprocess, 'run', side_effect=AssertionError('env-only called native mutation')), \
                patch.object(proxy.subprocess, 'check_output', side_effect=AssertionError('env-only called native mutation')), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            yield output

    def test_env_only_exact_line_change_and_no_native_mutation(self):
        self.api('own_tailnet_addresses')
        before = self.env.read_bytes()
        original = br.run_bounded

        def real_syntax_check_or_app_read(argv, *, timeout):
            if argv[0] == '/bin/zsh':
                return original(argv, timeout=timeout)
            self.assertEqual(argv, [APP_BIN, 'status', '--json'])
            return {'status': 'OK', 'returncode': 0, 'stdout': json.dumps(ONLINE_SELF)}

        with patch.object(proxy.os.path, 'isfile', side_effect=lambda path: path == APP_BIN), \
                patch.object(proxy.os, 'access', return_value=True), \
                patch.object(br, 'run_bounded', side_effect=real_syntax_check_or_app_read), self.cli():
            proxy.main()
        expected = before.replace(b'192.168.31.237"', b'192.168.31.237,' + IP.encode() + b'"')
        self.assertEqual(self.env.read_bytes(), expected)
        self.assertEqual(stat.S_IMODE(self.env.stat().st_mode), 0o600)
        backups = list(self.env.parent.glob('proxy-env-before-*/proxy.zsh'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_bytes(), before)
        self.assertEqual(stat.S_IMODE(backups[0].parent.stat().st_mode), 0o700)

    def test_identical_exception_is_inode_and_backup_idempotent(self):
        self.api('own_tailnet_addresses')
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli():
            proxy.main()
        before = self.env.stat()
        files = set(self.env.parent.rglob('*'))
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli():
            proxy.main()
        after = self.env.stat()
        self.assertEqual((before.st_ino, before.st_mtime_ns), (after.st_ino, after.st_mtime_ns))
        self.assertEqual(files, set(self.env.parent.rglob('*')))

    def test_default_render_is_original_bytes_without_tailnet_query(self):
        fn = self.api('render_proxy_env')
        self.api('own_tailnet_addresses')
        with patch.object(proxy, 'own_tailnet_addresses', side_effect=AssertionError('default queried tailnet')):
            self.assertEqual(fn(7890, LEGACY.encode()), EXPECTED_DEFAULT.encode())
            self.assertEqual(fn(7890, None), EXPECTED_DEFAULT.encode())

    def test_setup_replay_retains_only_verified_self_exception(self):
        fn = self.api('render_proxy_env')
        existing = LEGACY.replace('192.168.31.237"', '192.168.31.237,' + IP + '"').encode()
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}):
            result = fn(7890, existing)
        self.assertEqual(result, EXPECTED_DEFAULT.replace('192.168.77.109"', '192.168.77.109,' + IP + '"').encode())
        with patch.object(proxy, 'own_tailnet_addresses', return_value=set()):
            with self.assertRaises((ValueError, RuntimeError, SystemExit)):
                fn(7890, existing)

    def test_rejects_peer_cidr_wildcard_and_non_tailnet_before_write(self):
        self.api('own_tailnet_addresses')
        before = self.env.read_bytes()
        for value in ('100.124.50.75', '100.64.0.0/10', '100.*', '*', '192.168.77.103', '::1'):
            with self.subTest(value=value), patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli(ip=value):
                with self.assertRaises((ValueError, RuntimeError, SystemExit)):
                    proxy.main()
            self.assertEqual(self.env.read_bytes(), before)
        self.assertFalse(list(self.env.parent.glob('proxy-env-before-*')))

    def test_stale_source_hash_rejected_without_backup(self):
        self.api('own_tailnet_addresses')
        before = self.env.read_bytes()
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli(expected='0' * 64):
            with self.assertRaises((ValueError, RuntimeError, SystemExit)):
                proxy.main()
        self.assertEqual(self.env.read_bytes(), before)
        self.assertFalse(list(self.env.parent.glob('proxy-env-before-*')))

    def test_symlink_and_shell_expression_not_evaluated(self):
        self.api('own_tailnet_addresses')
        target = self.home / 'untouched'
        target.write_text(LEGACY)
        self.env.unlink()
        self.env.symlink_to(target)
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli():
            with self.assertRaises((ValueError, RuntimeError, SystemExit)):
                proxy.main()
        self.assertEqual(target.read_text(), LEGACY)
        self.env.unlink()
        marker = self.home / 'must-not-exist'
        self.env.write_text('export NO_PROXY="$(touch ' + str(marker) + ')"\n' + 'export no_proxy="$NO_PROXY"\n')
        self.env.chmod(0o600)
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli():
            with self.assertRaises((ValueError, RuntimeError, SystemExit)):
                proxy.main()
        self.assertFalse(marker.exists())

    def test_replace_failure_leaves_original_and_usable_backup(self):
        self.api('own_tailnet_addresses')
        before = self.env.read_bytes()
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli(), \
                patch.object(proxy.os, 'replace', side_effect=OSError('synthetic rename failure')):
            with self.assertRaises(OSError):
                proxy.main()
        self.assertEqual(self.env.read_bytes(), before)
        self.assertEqual(next(self.env.parent.glob('proxy-env-before-*/proxy.zsh')).read_bytes(), before)
        self.assertFalse(list(self.env.parent.glob('.proxy-env-*')))

    def test_tailnet_reader_requires_running_online_self_not_peer(self):
        fn = self.api('own_tailnet_addresses')
        for patcher in (patch.object(proxy.os.path, 'isfile', return_value=True),
                        patch.object(proxy.os, 'access', return_value=True)):
            patcher.start()
            self.addCleanup(patcher.stop)
        valid = {'BackendState': 'Running', 'Self': {'Online': True, 'TailscaleIPs': [IP]},
                 'Peer': {'other': {'TailscaleIPs': ['100.124.50.75']}}}
        def response(data, status='OK'):
            return {'status': status, 'ran': status == 'OK', 'returncode': 0 if status == 'OK' else None,
                    'stdout': json.dumps(data), 'stderr': ''}
        with patch.object(br, 'run_bounded', return_value=response(valid)) as run:
            self.assertEqual(fn(), {IP})
            self.assertLessEqual(run.call_args.kwargs['timeout'], 10)
        for data in ({**valid, 'BackendState': 'Stopped'}, {**valid, 'Self': {'Online': False, 'TailscaleIPs': [IP]}},
                     {**valid, 'Self': {}}, {'Peer': valid['Peer']}):
            with self.subTest(data=data), patch.object(br, 'run_bounded', return_value=response(data)):
                with self.assertRaises((ValueError, RuntimeError, SystemExit)):
                    fn()
        with patch.object(br, 'run_bounded', return_value=response({}, 'TIMEOUT')):
            with self.assertRaises((ValueError, RuntimeError, SystemExit)):
                fn()

    def test_cli_prefers_fixed_app_when_both_paths_are_available(self):
        fn = self.api('own_tailnet_addresses')
        with patch.object(proxy.os.path, 'isfile', return_value=True), \
                patch.object(proxy.os, 'access', return_value=True), \
                patch.object(proxy, 'bounded_read_command', return_value=json.dumps(ONLINE_SELF)) as read:
            self.assertEqual(fn(), {IP})
        read.assert_called_once_with([APP_BIN, 'status', '--json'])

    def test_cli_allows_fixed_brew_fallback_when_app_cannot_execute(self):
        fn = self.api('own_tailnet_addresses')
        for app_exists in (False, True):
            with self.subTest(app_exists=app_exists), \
                    patch.object(proxy.os.path, 'isfile', side_effect=lambda path: path == BREW_BIN or app_exists), \
                    patch.object(proxy.os, 'access', side_effect=lambda path, mode: path == BREW_BIN and mode == os.X_OK), \
                    patch.object(proxy, 'bounded_read_command', return_value=json.dumps(ONLINE_SELF)) as read:
                self.assertEqual(fn(), {IP})
            read.assert_called_once_with([BREW_BIN, 'status', '--json'])

    def test_cli_rejects_missing_fixed_executables_without_path_search(self):
        fn = self.api('own_tailnet_addresses')
        with patch.dict(os.environ, {'PATH': str(self.home)}), \
                patch.object(proxy.os.path, 'isfile', return_value=False), \
                patch.object(proxy, 'bounded_read_command', return_value=json.dumps(ONLINE_SELF)) as read:
            with self.assertRaisesRegex(RuntimeError, 'Tailscale.*executable'):
                fn()
        read.assert_not_called()

    def test_app_command_failure_does_not_fall_back_to_brew(self):
        fn = self.api('own_tailnet_addresses')
        with patch.object(proxy.os.path, 'isfile', return_value=True), \
                patch.object(proxy.os, 'access', return_value=True), \
                patch.object(proxy, 'bounded_read_command', side_effect=RuntimeError('status failed')) as read:
            with self.assertRaisesRegex(RuntimeError, 'status failed'):
                fn()
        read.assert_called_once_with([APP_BIN, 'status', '--json'])

    def test_concurrent_edit_is_not_overwritten(self):
        self.api('own_tailnet_addresses')
        external = LEGACY + '# another writer\n'
        def syntax_then_edit(argv):
            self.assertEqual(argv[:2], ['/bin/zsh', '-n'])
            self.env.write_text(external)
            return ''
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli(), \
                patch.object(proxy, 'bounded_read_command', side_effect=syntax_then_edit):
            with self.assertRaisesRegex(RuntimeError, 'changed before replace'):
                proxy.main()
        self.assertEqual(self.env.read_text(), external)
        self.assertFalse(list(self.env.parent.glob('.proxy-env-*')))

    def test_syntax_failure_does_not_publish_or_make_backup(self):
        self.api('own_tailnet_addresses')
        before = self.env.read_bytes()
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli(), \
                patch.object(proxy, 'bounded_read_command', side_effect=RuntimeError('syntax failed')):
            with self.assertRaisesRegex(RuntimeError, 'syntax failed'):
                proxy.main()
        self.assertEqual(self.env.read_bytes(), before)
        self.assertFalse(list(self.env.parent.glob('proxy-env-before-*')))
        self.assertFalse(list(self.env.parent.glob('.proxy-env-*')))

    def test_replay_validation_precedes_all_existing_setup_mutations(self):
        self.api('own_tailnet_addresses')
        self.env.write_text(LEGACY.replace('192.168.31.237"', '192.168.31.237,' + IP + '"'))
        before = self.env.read_bytes()
        args = ['install-proxy.py', '--mini-host', 'mini', '--mini-user', 'test']
        with patch.object(Path, 'home', return_value=self.home), patch.object(sys, 'argv', args), \
                patch.object(proxy, 'own_tailnet_addresses', return_value=set()), \
                patch.object(proxy.subprocess, 'run', side_effect=AssertionError('native mutation')), \
                patch.object(proxy.subprocess, 'check_output', side_effect=AssertionError('native mutation')):
            with self.assertRaisesRegex((ValueError, RuntimeError, SystemExit), 'Tailnet|tailnet|Self|self'):
                proxy.main()
        self.assertEqual(self.env.read_bytes(), before)

    def test_fresh_zsh_exports_both_names_and_preserves_external_proxy(self):
        self.api('own_tailnet_addresses')
        with patch.object(proxy, 'own_tailnet_addresses', return_value={IP}), self.cli():
            proxy.main()
        result = br.run_bounded(['/bin/zsh', '-fc', 'source "$1"; printf "%s\\n" "$NO_PROXY" "$no_proxy" "$HTTP_PROXY" "$HTTPS_PROXY" "$ALL_PROXY"', 'zsh', str(self.env)], timeout=5)
        self.assertEqual(result['returncode'], 0, result['stderr'])
        lines = result['stdout'].splitlines()
        self.assertEqual(lines[0], lines[1])
        self.assertTrue(lines[0].endswith(',' + IP))
        self.assertEqual(lines[2:], ['http://127.0.0.1:7890', 'http://127.0.0.1:7890', 'socks5h://127.0.0.1:7890'])


if __name__ == '__main__':
    unittest.main()
