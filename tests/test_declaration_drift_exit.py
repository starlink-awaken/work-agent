import contextlib
import inspect
import io
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, 'scripts')
sys.path.insert(0, SCRIPTS)

import _declared_vs_measured as DVM  # noqa: E402
import agent_cell_probe  # noqa: E402
import bot_dispatch_probe  # noqa: E402
import card_records_probe  # noqa: E402
import compute_capability_probe  # noqa: E402
import curation_candidates_probe  # noqa: E402
import goal_vision_probe  # noqa: E402
import home_domain_probe  # noqa: E402
import kems_pipeline_probe  # noqa: E402
import memory_layer_probe  # noqa: E402
import model_gateway_probe  # noqa: E402
import plan_coverage_probe  # noqa: E402


class LocalDeclarationDriftTests(unittest.TestCase):
    def test_mismatch_is_local_drift(self):
        dm = {
            'verdict': 'DRIFTED',
            'checks': [{'state': 'MISMATCH'}],
            'other_machine': [{'state': 'MATCH'}],
            'self_conflict': [],
        }
        self.assertTrue(DVM.has_local_declaration_drift(dm))

    def test_self_conflict_is_local_drift(self):
        dm = {
            'verdict': 'DRIFTED',
            'checks': [],
            'other_machine': [],
            'self_conflict': [{'path': 'x'}],
        }
        self.assertTrue(DVM.has_local_declaration_drift(dm))

    def test_other_machine_and_unverifiable_are_not_local_drift(self):
        for dm in (
            {'verdict': 'UNVERIFIABLE', 'checks': [], 'other_machine': [
                {'path': 'x', 'machine': 'other'}], 'self_conflict': []},
            {'verdict': 'DRIFTED', 'checks': [], 'other_machine': [
                {'path': 'x', 'machine': 'other'}], 'self_conflict': []},
        ):
            self.assertFalse(DVM.has_local_declaration_drift(dm))

    def test_invalid_report_is_not_local_drift(self):
        self.assertFalse(DVM.has_local_declaration_drift(None))


class DeclarationDriftExitWiringTests(unittest.TestCase):
    EXPECTED = {
        'agent_cell_probe': '6',
        'bot_dispatch_probe': '10',
        'card_records_probe': '7',
        'compute_capability_probe': '5',
        'goal_vision_probe': '6',
        'home_domain_probe': '3',
        'kems_pipeline_probe': '5',
        'memory_layer_probe': '3',
        'model_gateway_probe': '5',
        'plan_coverage_probe': '3',
    }

    def test_every_wired_probe_has_the_opt_in_exit_contract(self):
        for module_name, code in self.EXPECTED.items():
            with self.subTest(module=module_name):
                module = __import__(module_name)
                text = inspect.getsource(module)
                self.assertIn('--fail-on-declaration-drift', text)
                self.assertIn('has_local_declaration_drift', text)
                self.assertIn('本机声明漂移:', text)
                self.assertIn('return %s' % code, text)

    def test_curation_has_no_unwired_declaration_exit(self):
        text = inspect.getsource(curation_candidates_probe)
        self.assertNotIn('declared_vs_measured', text)
        self.assertNotIn('--fail-on-declaration-drift', text)

    def test_plan_coverage_reports_drift_without_opt_in(self):
        module = __import__('plan_coverage_probe')
        original = DVM.has_local_declaration_drift
        module._dvm.has_local_declaration_drift = lambda dm: True
        stdout = io.StringIO()
        stderr = io.StringIO()
        try:
            with contextlib.redirect_stdout(stdout), \
                    contextlib.redirect_stderr(stderr):
                rc = module.main(['--json', '--fail-on-declaration-drift'])
        finally:
            module._dvm.has_local_declaration_drift = original
        self.assertEqual(rc, 3)
        self.assertIn('本机声明漂移:', stderr.getvalue())


if __name__ == '__main__':
    unittest.main()
