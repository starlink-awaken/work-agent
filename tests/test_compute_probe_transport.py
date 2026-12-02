"""Hermetic action and SSH trust boundary regressions."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/compute_capability_probe.py'
spec = importlib.util.spec_from_file_location('compute_transport', SCRIPT)
PROBE = importlib.util.module_from_spec(spec)
spec.loader.exec_module(PROBE)


def asset(**changes):
    result = dict(asset_id='test', domain='home',
                  collection_policy='authorized_read_only', ssh_alias='studio-01',
                  allowed_actions=['read_system_facts'])
    result.update(changes)
    return result


class TestTransport(unittest.TestCase):
    def test_denied_actions_never_call_transport(self):
        for actions in (None, [], 'read_system_facts', {'read_system_facts': True},
                        ['other'], ['read_system_facts', 1]):
            with self.subTest(actions=actions), patch.object(PROBE._br, 'run_bounded') as spy:
                record = asset(allowed_actions=actions)
                allowed, denied = PROBE.authorised_assets([record], ['home'])
                self.assertEqual(allowed, [])
                self.assertTrue(denied[0]['reason'])
                PROBE.probe_usability(allowed)
                spy.assert_not_called()

    def test_domain_and_policy_never_call_transport(self):
        for changes in ({'domain': 'unit'}, {'collection_policy': 'skip'},
                        {'allowed_actions': None, 'reachability': 'LOCAL_VERIFIED', 'ssh_alias': None}):
            with self.subTest(changes=changes), patch.object(PROBE._br, 'run_bounded') as spy:
                allowed, denied = PROBE.authorised_assets([asset(**changes)], ['home'])
                self.assertFalse(allowed)
                self.assertTrue(denied)
                PROBE.probe_usability(allowed)
                spy.assert_not_called()

    def test_direct_incomplete_records_never_call_transport(self):
        for record in ({'asset_id': 'test', 'ssh_alias': 'studio-01'},
                       asset(allowed_actions=[]), asset(domain='unit')):
            with self.subTest(record=record), patch.object(PROBE._br, 'run_bounded') as spy:
                results, violations = PROBE.probe_usability([record])
                self.assertEqual(results[0]['state'], 'NOT_AUTHORIZED')
                self.assertEqual(violations, [])
                spy.assert_not_called()

    def test_missing_action_and_changed_allowed_records_are_rechecked(self):
        allowed, _ = PROBE.authorised_assets([asset()], ['home'])
        for changes in ({'allowed_actions': []}, {'allowed_actions': 'read_system_facts'},
                        {'allowed_actions': ['read_system_facts', None]},
                        {'domain': 'unit'}, {'collection_policy': 'skip'}):
            record = dict(allowed[0], **changes)
            with self.subTest(changes=changes), patch.object(PROBE._br, 'run_bounded') as spy:
                results, _ = PROBE.probe_usability([record])
                self.assertEqual(results[0]['state'], 'NOT_AUTHORIZED')
                spy.assert_not_called()
        record = asset()
        del record['allowed_actions']
        with patch.object(PROBE._br, 'run_bounded') as spy:
            allowed, denied = PROBE.authorised_assets([record], ['home'])
            self.assertFalse(allowed)
            self.assertTrue(denied)
            results, _ = PROBE.probe_usability([record])
            self.assertEqual(results[0]['state'], 'NOT_AUTHORIZED')
            spy.assert_not_called()

    def test_authorized_local_record_never_calls_transport(self):
        for reachability, state in (('LOCAL_VERIFIED', 'LOCAL'), ('UNKNOWN', 'NO_ALIAS')):
            with self.subTest(reachability=reachability), patch.object(PROBE._br, 'run_bounded') as spy:
                allowed, _ = PROBE.authorised_assets(
                    [asset(ssh_alias=None, reachability=reachability)], ['home'])
                results, _ = PROBE.probe_usability(allowed)
                self.assertEqual(results[0]['state'], state)
                spy.assert_not_called()

    def test_bad_alias_never_calls_transport(self):
        for alias in ('-oProxyCommand=id', 'studio true', 'a\nb', 'a\x00b', '', None, 3, 'user@host', 'a;id'):
            with self.subTest(alias=alias), patch.object(PROBE._br, 'run_bounded') as spy:
                self.assertEqual(PROBE.probe_ssh(alias)['state'], 'ERROR')
                spy.assert_not_called()

    def test_authorized_path_reaches_strict_bounded_transport(self):
        with patch.object(PROBE._br, 'run_bounded', return_value=dict(
                status='OK', ran=True, returncode=0, stdout='', stderr='')) as spy:
            allowed, _ = PROBE.authorised_assets([asset()], ['home'])
            results, violations = PROBE.probe_usability(allowed)
            self.assertEqual(results[0]['state'], 'REACHABLE')
            self.assertEqual(violations, [])
            cmd = spy.call_args[0][0]
            self.assertEqual(cmd[-2:], ['studio-01', 'true'])
            for flag in ('StrictHostKeyChecking=yes', 'UpdateHostKeys=no', 'BatchMode=yes', 'ConnectTimeout=5'):
                self.assertIn(flag, cmd)

    def test_failure_states_never_promote_stdout(self):
        for stderr, expected in (('getpwuid: unknown uid 501', 'UNKNOWN'),
                                 ('Host key verification failed.', 'UNKNOWN'),
                                 ('Permission denied', 'AUTH_FAILED'),
                                 ('Could not resolve hostname', 'UNRESOLVABLE'),
                                 ('Connection timed out', 'TIMEOUT')):
            with self.subTest(stderr=stderr), patch.object(PROBE._br, 'run_bounded', return_value=dict(
                    status='OK', ran=True, returncode=255, stdout='success', stderr=stderr)):
                self.assertEqual(PROBE.probe_ssh('studio-01')['state'], expected)
        with patch.object(PROBE._br, 'run_bounded', return_value=dict(
                status='TIMEOUT', ran=False, returncode=None, stdout='', stderr='')):
            self.assertEqual(PROBE.probe_ssh('studio-01')['state'], 'ERROR')
