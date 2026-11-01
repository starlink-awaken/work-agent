"""Existing gateway maintenance must not ignore missing release inputs."""
import importlib.util
import os
import plistlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ops/studio'))
spec = importlib.util.spec_from_file_location('gateway_existing_installer', ROOT / 'ops/studio/install-monitor.py')
monitor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(monitor)
agent = importlib.import_module('agent_support')


class ExistingGatewayClosure(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='gateway-existing-test-')
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name).resolve()
        self.release = self.home / '.local/share/work-agent/releases' / ('c' * 12)
        for rel in monitor.GATEWAY_RELEASE_FILES:
            if rel in ('scripts/_bounded_read.py', 'scripts/_plist_reader.py'):
                continue
            path = self.release / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / rel).read_bytes())
            path.chmod(0o600)
        label = 'com.local.work-agent.studio-gateway'
        plist = self.home / 'Library/LaunchAgents' / (label + '.plist')
        plist.parent.mkdir(parents=True)
        plist.write_bytes(plistlib.dumps({
            'Label': label,
            'ProgramArguments': [str(self.home / '.local/share/work-agent/venv/bin/python'),
                                 str(self.release / 'scripts/model_gateway_probe.py'),
                                 '--mode', 'offline', '--json'],
            'RunAtLoad': True, 'ProcessType': 'Background'}))
        plist.chmod(0o600)

    def test_missing_gateway_dependencies_refuse_existing_maintenance(self):
        with patch.object(monitor, 'agent_present', side_effect=lambda _label, domain: domain == 'gui'):
            with self.assertRaises((ValueError, OSError)):
                monitor.plan_agent('gateway', home=self.home, script_root=self.release / 'scripts')

    def test_complete_release_tracks_every_gateway_input(self):
        for rel in ('scripts/_bounded_read.py', 'scripts/_plist_reader.py'):
            path = self.release / rel
            path.write_bytes((ROOT / rel).read_bytes())
            path.chmod(0o600)
        with patch.object(monitor, 'agent_present', side_effect=lambda _label, domain: domain == 'gui'):
            plan = monitor.plan_agent('gateway', home=self.home, script_root=self.release / 'scripts')
        self.assertEqual(plan['mode'], 'existing')
        for rel in monitor.GATEWAY_RELEASE_FILES:
            self.assertIn(str(self.release / rel), plan['source_digests'])

    def test_dependency_changed_after_review_fails_before_service_action(self):
        for rel in ('scripts/_bounded_read.py', 'scripts/_plist_reader.py'):
            path = self.release / rel
            path.write_bytes((ROOT / rel).read_bytes())
            path.chmod(0o600)
        with patch.object(monitor, 'agent_present', side_effect=lambda _label, domain: domain == 'gui'):
            plan = monitor.plan_agent('gateway', home=self.home, script_root=self.release / 'scripts')
        dependency = self.release / 'scripts/_bounded_read.py'
        dependency.write_bytes(b'changed after review')
        plist = self.home / 'Library/LaunchAgents/com.local.work-agent.studio-gateway.plist'
        before = plist.read_bytes()
        with patch.object(Path, 'home', return_value=self.home), \
             patch.object(agent, 'agent_present', side_effect=lambda _label, domain: domain == 'gui'), \
             patch.object(agent.subprocess, 'run') as native:
            with self.assertRaisesRegex(RuntimeError, 'dependency changed'):
                agent.install_agent(plan['data'], replace=True, domain='gui',
                                    execution_inputs=plan['execution_inputs'],
                                    expected_plist=plan['installed_input'])
        native.assert_not_called()
        self.assertEqual(plist.read_bytes(), before)

    def test_fifo_dependency_is_rejected_without_blocking(self):
        fifo = self.release / 'scripts/_bounded_read.py'
        os.mkfifo(fifo)
        spec = importlib.util.spec_from_file_location('bounded_fifo_test', ROOT / 'scripts/_bounded_read.py')
        bounded = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bounded)
        code = ('import sys; from pathlib import Path; '
                'sys.path.insert(0, sys.argv[1]); '
                'import agent_support; agent_support.read_input(Path(sys.argv[2]))')
        result = bounded.run_bounded([sys.executable, '-B', '-c', code,
                                      str(ROOT / 'ops/studio'), str(fifo)], timeout=1)
        self.assertTrue(result['ran'], result)
        self.assertEqual(result['status'], bounded.STATUS_FAILED, result)
        self.assertIn('Input owner, mode or type is invalid', result['stderr'])


if __name__ == '__main__':
    unittest.main()
