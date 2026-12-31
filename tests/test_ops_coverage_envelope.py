"""Shareable passive coverage: no raw host IDs, paths, commands or operations."""
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'ops_digest.py'
SPEC = importlib.util.spec_from_file_location('ops_coverage_envelope', SCRIPT)
DIGEST = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DIGEST)
NOW = datetime(2026, 12, 31, 12, tzinfo=timezone.utc)  # noqa: UP017


class CoverageEnvelope(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def write(self, rel, payload):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload))

    def envelope(self, now=NOW):
        report = DIGEST.build(self.root, now)
        return DIGEST.coverage_envelope(report, source_head='a' * 40, script_sha256='b' * 64)

    def test_no_inputs_are_unknown_not_zero(self):
        env = self.envelope()
        self.assertEqual(env['schema'], 'work-agent.coverage-observation/v1')
        self.assertIsNone(env['coverage']['declared_asset_count'])
        self.assertIsNone(env['coverage']['current_successful_ssh_observation_count'])
        self.assertEqual(env['snapshot']['state'], 'MISSING')
        self.assertIsNone(env['snapshot']['expires_at'])
        self.assertEqual(env['business_health'], 'UNKNOWN')
        self.assertFalse(env['execution_authority'])

    def test_aggregate_omits_identifiers_and_uses_snapshot_deadline(self):
        self.write('config/assets.json', {'schema_version': 'work-agent.assets/v1', 'updated_at': NOW.isoformat(),
            'assets': [{'asset_id': 'mini'}, {'asset_id': 'studio'}]})
        observed = NOW - timedelta(hours=2)
        self.write('reports/local/fleet/private-host-filename.json', {'schema_version': 'work-agent.fleet-observations/v1',
            'generated_at': observed.isoformat(), 'observations': [
                {'asset_id': 'mini', 'status': 'OK', 'observed_at': observed.isoformat()}]})
        env = self.envelope()
        self.assertEqual(env['coverage']['declared_asset_count'], 2)
        self.assertEqual(env['coverage']['selected_snapshot_asset_count'], 1)
        self.assertEqual(env['coverage']['declared_missing_count'], 1)
        self.assertEqual(env['coverage']['current_successful_ssh_observation_count'], 1)
        self.assertEqual(env['snapshot']['observed_at'], observed.isoformat())
        self.assertEqual(env['snapshot']['expires_at'], (observed + timedelta(days=1)).isoformat())
        raw = json.dumps(env)
        for private in ('mini', 'studio', 'private-host-filename', 'reports/local', 'next_steps', 'safe_collector', 'cloud_posture'):
            self.assertNotIn(private, raw)
        later = self.envelope(NOW + timedelta(hours=23))
        self.assertEqual(later['snapshot']['state'], 'STALE')
        self.assertIsNone(later['coverage']['current_successful_ssh_observation_count'])
        self.assertEqual(later['snapshot']['expires_at'], env['snapshot']['expires_at'])

    def test_empty_snapshot_is_measured_zero(self):
        self.write('config/assets.json', {'schema_version': 'work-agent.assets/v1', 'updated_at': NOW.isoformat(), 'assets': []})
        self.write('reports/local/fleet/empty.json', {'schema_version': 'work-agent.fleet-observations/v1',
            'generated_at': NOW.isoformat(), 'observations': []})
        env = self.envelope()
        self.assertEqual(env['coverage']['current_successful_ssh_observation_count'], 0)
        self.assertEqual(env['coverage']['declared_missing_count'], 0)

    def test_newer_invalid_input_does_not_certify_prior_snapshot(self):
        self.write('config/assets.json', {'schema_version': 'work-agent.assets/v1', 'updated_at': NOW.isoformat(),
            'assets': [{'asset_id': 'mini'}]})
        self.write('reports/local/fleet/one.json', {'schema_version': 'work-agent.fleet-observations/v1',
            'generated_at': NOW.isoformat(), 'observations': [
                {'asset_id': 'mini', 'status': 'OK', 'observed_at': NOW.isoformat()}]})
        self.write('reports/local/fleet/bad.json', {'not_valid': True})
        env = self.envelope()
        self.assertEqual(env['snapshot']['state'], 'INVALID')
        self.assertIsNone(env['coverage']['current_successful_ssh_observation_count'])
        self.assertEqual(env['coverage']['selected_snapshot_asset_count'], 1)

    def test_json_cli_stdout_only_and_no_private_output(self):
        import contextlib
        import io
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            rc = DIGEST.main(['--repo-root', str(self.root), '--coverage-json'])
        self.assertEqual(rc, 0)
        env = json.loads(stdout.getvalue())
        self.assertEqual(env['scope'], 'PASSIVE_LOCAL_COUNT_ONLY')
        self.assertEqual(env['provenance']['source_head'], 'UNKNOWN')
        self.assertFalse((self.root / 'reports/local/ops-digests').exists())
        self.assertEqual(list(self.root.iterdir()), [])
