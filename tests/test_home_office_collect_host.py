"""Hermetic contracts for the HOP3 Linux candidate collector and byte cap."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('hop3_collect', ROOT / 'ops/home-office/collect_host.py')
COLLECTOR = importlib.util.module_from_spec(spec)
spec.loader.exec_module(COLLECTOR)
BR = COLLECTOR._br


class CaptureLimitContract(unittest.TestCase):
    def test_combined_stdout_stderr_flood_is_capped_and_never_success(self):
        result = BR.run_bounded(
            [sys.executable, '-c', "import os; os.write(1,b'x'*4096); os.write(2,b'y'*4096)"],
            timeout=2, max_output_bytes=512)
        self.assertEqual(result['status'], BR.STATUS_FAILED)
        self.assertTrue(result['output_limit_exceeded'])
        self.assertFalse(result['ran'])
        self.assertIsNone(result['returncode'])
        self.assertLessEqual(len(result['stdout'].encode()) + len(result['stderr'].encode()), 512)

    def test_stderr_only_flood_is_also_capped(self):
        result = BR.run_bounded([sys.executable, '-c', "import os; os.write(2,b'x'*8192)"],
                                timeout=2, max_output_bytes=128)
        self.assertTrue(result['output_limit_exceeded'])
        self.assertEqual(len(result['stderr']), 128)

    def test_no_output_hang_is_timeout_not_zero(self):
        result = BR.run_bounded([sys.executable, '-c', 'import time; time.sleep(30)'],
                                timeout=0.1, max_output_bytes=128)
        self.assertEqual(result['status'], BR.STATUS_TIMEOUT)
        self.assertIsNone(result['returncode'])
        self.assertFalse(result['ran'])

    def test_small_and_exact_limit_output_and_nonzero_exit(self):
        result = BR.run_bounded([sys.executable, '-c', "import os; os.write(1,b'abcd')"],
                                timeout=2, max_output_bytes=4)
        self.assertEqual(result['status'], BR.STATUS_OK)
        self.assertTrue(result['ran'])
        self.assertFalse(result['output_limit_exceeded'])
        self.assertEqual(result['stdout'], 'abcd')
        result = BR.run_bounded([sys.executable, '-c', "raise SystemExit(3)"],
                                timeout=2, max_output_bytes=4)
        self.assertEqual(result['status'], BR.STATUS_FAILED)
        self.assertTrue(result['ran'])
        self.assertEqual(result['returncode'], 3)

    def test_invalid_limit_combinations_rejected(self):
        for kwargs in ({'max_output_bytes': 0}, {'max_output_bytes': True},
                       {'max_output_bytes': 10, 'capture': False},
                       {'max_output_bytes': 10, 'input': 'x'}):
            with self.assertRaises(ValueError):
                BR.run_bounded(['not-executed'], **kwargs)


class CollectorContract(unittest.TestCase):
    def test_fifo_missing_empty_and_oversize_file_reads_remain_distinct(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fifo = root / 'fifo'
            os.mkfifo(fifo)
            with mock.patch.object(COLLECTOR, 'TIMEOUT', 0.1):
                self.assertEqual(COLLECTOR.read_record(fifo)['status'], BR.STATUS_TIMEOUT)
            self.assertEqual(COLLECTOR.read_record(root / 'absent')['status'], BR.STATUS_MISSING)
            empty = root / 'empty'
            empty.write_text('')
            self.assertEqual(COLLECTOR.read_record(empty), {'status': BR.STATUS_OK, 'text': '', 'truncated': False})
            empty.write_text('12345')
            self.assertEqual(COLLECTOR.read_record(empty, limit=4)['status'], 'OUTPUT_LIMIT')

    def test_fixed_plan_opt_ins_and_unknown_command_rejection(self):
        self.assertEqual(set(COLLECTOR.command_plan()), {'lscpu', 'block_devices', 'virtualization_context'})
        self.assertIn('pve_storage', COLLECTOR.command_plan(include_pve=True))
        self.assertNotIn('network_addresses', COLLECTOR.command_plan(include_pve=True))
        self.assertIn('network_routes', COLLECTOR.command_plan(include_network=True))
        with self.assertRaises(ValueError):
            COLLECTOR.run_read_command(['sh', '-c', 'touch unsafe'])

    def test_command_missing_timeout_failure_and_limit_never_become_empty_success(self):
        with mock.patch.object(BR, 'call_bounded', return_value=(BR.STATUS_OK, None)):
            result = COLLECTOR.run_read_command(['systemd-detect-virt'])
            self.assertEqual(result['status'], 'unavailable')
            self.assertIsNone(result['output'])
        for read_status, limit in [(BR.STATUS_TIMEOUT, False), (BR.STATUS_FAILED, False), (BR.STATUS_FAILED, True)]:
            with mock.patch.object(BR, 'call_bounded', return_value=(BR.STATUS_OK, '/fixture/bin/tool')), mock.patch.object(
                BR, 'run_bounded', return_value={'status': read_status, 'ran': False, 'stdout': '{"valid":true}',
                                               'stderr': '', 'returncode': None, 'output_limit_exceeded': limit}):
                result = COLLECTOR.run_read_command(['systemd-detect-virt'])
                self.assertNotEqual(result['status'], 'ok')
                self.assertIsNone(result['output'])
                if limit:
                    self.assertEqual(result['read_status'], 'OUTPUT_LIMIT')
                    self.assertTrue(result['truncated'])

    def test_virtualization_success_keeps_renderer_compatible_payload(self):
        with mock.patch.object(BR, 'call_bounded', return_value=(BR.STATUS_OK, '/fixture/bin/tool')), mock.patch.object(
            BR, 'run_bounded', return_value={'status': BR.STATUS_OK, 'ran': True, 'stdout': 'kvm\n',
                                           'stderr': '', 'returncode': 0, 'output_limit_exceeded': False}) as runner:
            result = COLLECTOR.run_read_command(['systemd-detect-virt'])
            self.assertEqual(result['status'], 'ok')
            self.assertEqual(result['output'], 'kvm')
            self.assertEqual(runner.call_args.kwargs['max_output_bytes'], COLLECTOR.OUTPUT_LIMIT)

    def test_bare_metal_detector_normalizes_only_complete_none_rc1(self):
        evidence = {'status': BR.STATUS_FAILED, 'ran': True, 'stdout': 'none\n',
                    'stderr': '', 'returncode': 1, 'output_limit_exceeded': False}
        with mock.patch.object(BR, 'call_bounded', return_value=(BR.STATUS_OK, '/fixture/bin/tool')), \
             mock.patch.object(BR, 'run_bounded', return_value=evidence):
            result = COLLECTOR.run_read_command(['systemd-detect-virt'])
        self.assertEqual(result['status'], 'nonzero')
        self.assertEqual(result['read_status'], BR.STATUS_OK)
        self.assertEqual(result['returncode'], 1)
        self.assertEqual(result['output'], 'none')
        self.assertIs(result['truncated'], False)

    def test_bare_metal_exception_never_accepts_other_failures_or_commands(self):
        evidence = {'status': BR.STATUS_FAILED, 'ran': True, 'stdout': 'none\n',
                    'stderr': '', 'returncode': 1, 'output_limit_exceeded': False}
        variants = [('stderr', 'warning'), ('stderr', '\n'), ('returncode', 2),
            ('returncode', None), ('returncode', True), ('returncode', False),
            ('output_limit_exceeded', True), ('status', BR.STATUS_TIMEOUT),
            ('ran', False), ('stdout', 'kvm'), ('stdout', '')]
        for key, value in variants:
            changed = dict(evidence, **{key: value})
            with self.subTest(key=key, value=value), \
                 mock.patch.object(BR, 'call_bounded', return_value=(BR.STATUS_OK, '/fixture/bin/tool')), \
                 mock.patch.object(BR, 'run_bounded', return_value=changed):
                result = COLLECTOR.run_read_command(['systemd-detect-virt'])
                self.assertNotEqual(result['status'], 'nonzero')
                self.assertIsNone(result['output'])
        with mock.patch.object(BR, 'call_bounded', return_value=(BR.STATUS_OK, '/fixture/bin/tool')), \
             mock.patch.object(BR, 'run_bounded', return_value=evidence):
            result = COLLECTOR.run_read_command(['lscpu', '--json'])
        self.assertEqual(result['status'], 'error')
        self.assertIsNone(result['output'])

    def test_report_uses_only_fixture_data_and_does_not_export_machine_id(self):
        def reader(path, limit=0):
            values = {'/etc/os-release': 'ID=ubuntu\nVERSION_ID="26.04"',
                      '/etc/machine-id': 'fixture-secret-id', '/proc/meminfo': 'MemTotal: 123 kB'}
            return {'status': BR.STATUS_OK if path in values else BR.STATUS_MISSING,
                    'text': values.get(path), 'truncated': False}
        with mock.patch.object(COLLECTOR.platform, 'node', return_value='fixture-host'), mock.patch.object(
            COLLECTOR.platform, 'release', return_value='fixture-kernel'), mock.patch.object(
            COLLECTOR.platform, 'machine', return_value='fixture-arch'), mock.patch.object(COLLECTOR.os, 'cpu_count', return_value=3):
            report = COLLECTOR.collect('staging-01', reader=reader,
                command_runner=lambda argv: {'status': 'ok', 'output': 'kvm'},
                disk_reader=lambda: (BR.STATUS_TIMEOUT, None))
        self.assertEqual(report['schema_version'], 1)
        self.assertTrue(report['read_only_inventory'])
        self.assertEqual(report['logical_role'], 'staging-01')
        self.assertEqual(report['actual_hostname'], 'fixture-host')
        self.assertEqual(report['os_release']['ID'], 'ubuntu')
        self.assertEqual(report['commands']['virtualization_context']['output'], 'kvm')
        self.assertIsNone(report['cpu']['selected_features']['avx2'])
        self.assertEqual(report['read_status']['cpu']['status'], BR.STATUS_MISSING)
        self.assertIsNone(report['root_filesystem'])
        self.assertEqual(report['identity_hint']['status'], BR.STATUS_OK)
        self.assertFalse(report['identity_hint']['identity_verified'])
        self.assertNotIn('fixture-secret-id', json.dumps(report))
        self.assertEqual(report['memory']['MemTotal_bytes'], 123 * 1024)

    def test_nonlinux_and_invalid_role_reject_before_collection(self):
        with mock.patch.object(COLLECTOR, 'collect') as collect, mock.patch.object(
            COLLECTOR.platform, 'system', return_value='Darwin'), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                COLLECTOR.main(['--role', 'app-hv-01'])
            with self.assertRaises(SystemExit):
                COLLECTOR.main(['--role', 'x;false'])
            collect.assert_not_called()

    def test_main_outputs_json_without_writing_state(self):
        output = io.StringIO()
        with mock.patch.object(COLLECTOR.platform, 'system', return_value='Linux'), mock.patch.object(
            COLLECTOR, 'collect', return_value={'schema_version': 1}) as collect, contextlib.redirect_stdout(output):
            self.assertEqual(COLLECTOR.main(['--role', 'ops-01', '--include-pve']), 0)
            self.assertEqual(json.loads(output.getvalue()), {'schema_version': 1})
            self.assertEqual(collect.call_args.kwargs, {'include_network': False, 'include_pve': True})


if __name__ == '__main__':
    unittest.main()
