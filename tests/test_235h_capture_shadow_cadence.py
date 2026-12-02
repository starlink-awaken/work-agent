"""Exercise the one-shot archive with actual checker inputs and a private filesystem."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
from threading import Barrier
import unittest

HERE = Path(__file__).resolve().parents[1] / 'ops' / '235h-field'
CHECKER = HERE / 'check_shadow_cadence.py'
START = 1795776840
DUE = 1796381685


def mode(path):
    return stat.S_IMODE(path.stat().st_mode)


class CaptureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (HERE / 'capture_shadow_cadence.py').is_file():
            return
        cls.fixture_program = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.fixture_program.cleanup)
        module_dir = Path(cls.fixture_program.name)
        for source in (HERE / 'capture_shadow_cadence.py', CHECKER):
            shutil.copyfile(source, module_dir / source.name)
        spec = importlib.util.spec_from_file_location('test_cadence_capture', module_dir / 'capture_shadow_cadence.py')
        cls.capture_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.capture_module)

    def setUp(self):
        self.assertTrue(hasattr(self, 'capture_module'), 'one-shot capture entrypoint is missing')
        self.module = self.capture_module
        self.checker = self.module.CHECKER
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        work_dir = Path(work.name)
        self.root = work_dir / 'state'
        self.root.mkdir(mode=0o750)
        self.comparison = work_dir / 'original-comparison.json'
        self.proof = work_dir / 'original-proof.json'
        self.archive = self.root / f'window-{START}'

    def capture(self, *, now=DUE, verify=lambda: None):
        return self.module.capture(self.root, self.comparison, self.proof, now=now, verify=verify,
                                   owner=os.geteuid(), group=os.getegid())

    def make_inputs(self, count=2016, *, failed=False, proof_count=None):
        cycles = []
        proofs = []
        for index in range(count):
            slot = START + 300 * index
            sample = dict.fromkeys(self.checker.HOSTS, 'PAIRED')
            if failed and index == 0:
                sample[self.checker.HOSTS[0]] = 'private_transport_detail'
            call_id = f'{index + 1:032x}'
            cycles.append({'invocation_id': call_id, 'checked_at': slot + 3, 'results': sample})
            if proof_count is None or index < proof_count:
                proofs.append({'invocation_id': call_id, 'timer_at_us': (slot + 1) * 1_000_000,
                               'checked_at_us': (slot + 3) * 1_000_000})
        comparison = {'version': 1, 'site_source': self.checker.SITE, 'central_source': self.checker.CENTRAL,
                      'checked_at': DUE - 5, 'rows': dict.fromkeys(self.checker.HOSTS, {}), 'cycles': cycles}
        for path, value in ((self.comparison, comparison), (self.proof, {'version': 1, 'proofs': proofs})):
            path.write_bytes(json.dumps(value, indent=1).encode() + b'\n \n')
            path.chmod(0o600)

    def test_early_refusal_before_reading_sources(self):
        def must_not_probe():
            self.fail('early capture queried manager')

        with self.assertRaisesRegex(self.module.CaptureRefused, 'before_capture_deadline'):
            self.capture(now=DUE - 1, verify=must_not_probe)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_verified_requires_2016_manager_slots_and_five_paired_hosts(self):
        self.make_inputs()
        receipt = self.capture()
        self.assertEqual(receipt['status'], 'VERIFIED')
        self.assertEqual(receipt['source_health'], 'COMPLETE_PAIRS')
        self.assertEqual(receipt['report']['slots']['native'], 2016)
        self.assertEqual(receipt['report']['window']['native_provenance'], 'manager')
        self.assertTrue(all(row == {'paired': 2016, 'failed': 0} for row in receipt['report']['nodes'].values()))
        self.assertFalse(receipt['authorizes_switch'])
        self.assertEqual(json.loads((self.archive / 'receipt.json').read_bytes()), receipt)
        self.assertEqual(mode(self.archive), 0o750)
        self.assertEqual(mode(self.archive / 'receipt.json'), 0o640)
        for name, source in (('comparison.json', self.comparison), ('proofs.json', self.proof)):
            saved = self.archive / name
            self.assertEqual(mode(saved), 0o600)
            self.assertEqual(saved.read_bytes(), source.read_bytes())
            self.assertEqual(receipt['inputs'][name]['sha256'], hashlib.sha256(source.read_bytes()).hexdigest())
        self.assertEqual(list(self.root.iterdir()), [self.archive])

    def test_native_complete_window_with_failed_pair_is_incomplete(self):
        self.make_inputs(failed=True)
        receipt = self.capture()
        self.assertEqual(receipt['status'], 'INCOMPLETE')
        self.assertEqual(receipt['report']['slots']['native'], 2016)
        self.assertEqual(receipt['report']['nodes'][self.checker.SITE], {'paired': 2015, 'failed': 1})
        self.assertFalse(receipt['authorizes_switch'])
        self.assertNotIn('private_transport_detail', json.dumps(receipt))

    def test_incomplete_without_healthy_samples_preserves_both_inputs(self):
        self.make_inputs(count=1, proof_count=0)
        receipt = self.capture()
        self.assertEqual(receipt['status'], 'INCOMPLETE')
        self.assertEqual(receipt['source_health'], 'NO_PAIRS')
        self.assertEqual(receipt['report']['slots']['recorded_without_manager_proof'], 1)
        self.assertEqual(set(receipt['inputs']), {'comparison.json', 'proofs.json'})
        self.assertFalse(receipt['authorizes_switch'])

    def test_capture_error_preserves_only_valid_input_and_no_raw_diagnostic(self):
        self.make_inputs(count=0)
        self.proof.write_bytes(b'{"version": 1, "proofs": [], "proofs": ["private"]}')
        receipt = self.capture()
        self.assertEqual(receipt['status'], 'CAPTURE_ERROR')
        self.assertEqual(receipt['source_health'], 'FAILED')
        self.assertIn('manager_proof_json_invalid', receipt['errors'])
        self.assertEqual(set(receipt['inputs']), {'comparison.json'})
        self.assertFalse((self.archive / 'proofs.json').exists())
        self.assertFalse(receipt['authorizes_switch'])
        self.assertNotIn('private', json.dumps(receipt))

    def test_failed_environment_has_error_receipt_and_retains_exact_valid_inputs(self):
        self.make_inputs(count=1)

        def clock_unsynced():
            raise self.checker.CadenceError('site_clock_not_synchronized')

        receipt = self.capture(verify=clock_unsynced)
        self.assertEqual(receipt['status'], 'CAPTURE_ERROR')
        self.assertEqual(receipt['source_health'], 'FAILED')
        self.assertEqual(receipt['errors'], ['site_clock_not_synchronized'])
        self.assertEqual(set(receipt['inputs']), {'comparison.json', 'proofs.json'})

    def test_existing_archive_preserved(self):
        self.make_inputs(count=0)
        first = self.capture()
        before = (self.archive / 'receipt.json').read_bytes()
        self.make_inputs(count=2)
        with self.assertRaisesRegex(self.module.CaptureRefused, 'archive_exists'):
            self.capture()
        self.assertEqual((self.archive / 'receipt.json').read_bytes(), before)
        self.assertEqual(json.loads(before), first)
        self.assertEqual(list(self.root.iterdir()), [self.archive])


    def test_concurrent_capture_publishes_exactly_one_new_directory(self):
        self.make_inputs(count=1)
        verified = Barrier(2, timeout=3)

        def writer():
            try:
                return self.capture(verify=verified.wait)["status"]
            except self.module.CaptureRefused as error:
                return str(error)

        with ThreadPoolExecutor(max_workers=2) as pool:
            runs = [pool.submit(writer) for _ in range(2)]
            self.assertCountEqual([run.result(timeout=4) for run in runs], ["INCOMPLETE", "archive_exists"])
        self.assertEqual(list(self.root.iterdir()), [self.archive])
        receipt = json.loads((self.archive / 'receipt.json').read_bytes())
        self.assertEqual(receipt['status'], 'INCOMPLETE')
        self.assertEqual(len(receipt['inputs']), 2)

    def test_symlink_input_rejected_without_reading_target(self):
        self.make_inputs(count=1)
        renamed = self.proof.with_suffix('.unapproved')
        self.proof.rename(renamed)
        self.proof.symlink_to(renamed)
        receipt = self.capture()
        self.assertEqual(receipt['status'], 'CAPTURE_ERROR')
        self.assertEqual(receipt['errors'], ['manager_proof_file_unavailable'])
        self.assertEqual(set(receipt['inputs']), {'comparison.json'})
        self.assertFalse((self.archive / 'proofs.json').exists())


if __name__ == '__main__':
    unittest.main()
