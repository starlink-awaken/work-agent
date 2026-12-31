"""Read-only digest coverage from fixed local synthetic reports (no collectors)."""

import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'ops_digest.py'
SPEC = importlib.util.spec_from_file_location('ops_digest_coverage', SCRIPT)
assert SPEC is not None and SPEC.loader is not None
DIGEST = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(DIGEST)
NOW = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)  # noqa: UP017 -- macOS Python 3.9 compatibility


def write(root, path, obj):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(obj))


def assets(root, ids):
    write(root, 'config/assets.json', {'schema_version': 'work-agent.assets/v1',
          'updated_at': NOW.isoformat(), 'assets': [{'asset_id': asset} for asset in ids]})


def snapshot(root, rows, when=NOW, name='one'):
    write(root, f'reports/local/fleet/{name}.json', {'schema_version': 'work-agent.fleet-observations/v1',
          'generated_at': when.isoformat(), 'observations': rows})


def observation(asset, status='OK', when=NOW):
    return {'asset_id': asset, 'status': status, 'observed_at': when.isoformat()}


class DigestCoverage(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_missing_inputs_are_unknown_not_zero(self):
        report = DIGEST.build(self.root, NOW)
        coverage = report['collector_coverage']
        self.assertIsNone(coverage['declared_asset_count'])
        self.assertIsNone(coverage['selected_snapshot_asset_count'])
        self.assertIsNone(coverage['current_successful_ssh_observation_count'])
        self.assertIsNone(report['materials']['planned_count'])
        report.update(source_head='a' * 40, script_sha256='b' * 64)
        self.assertIn('planned：UNKNOWN', DIGEST.render(report))

    def test_current_repository_declaration_is_counted_without_observation(self):
        # Exact registered data, not a regenerated subset or a live probe.
        declaration = json.loads((SCRIPT.parents[1] / 'config/assets.json').read_text())
        expected_count = len(declaration['assets'])
        write(self.root, 'config/assets.json', declaration)
        report = DIGEST.build(self.root, NOW)
        coverage = report['collector_coverage']
        self.assertEqual(coverage['declared_asset_count'], expected_count)
        self.assertEqual(report['assets']['registered_count'], expected_count)
        self.assertIsNone(coverage['current_successful_ssh_observation_count'])
        self.assertEqual(coverage['business_health'], 'UNKNOWN')
        # Date-only registry revision cannot be promoted to a timestamp.
        if 'T' not in declaration['updated_at']:
            self.assertEqual(coverage['registry_state'], 'UNKNOWN')

    def test_new_declaration_does_not_grant_observation_authority(self):
        assets(self.root, ['mini', 'fixture-new'])
        snapshot(self.root, [observation('fixture-new')])
        coverage = DIGEST.build(self.root, NOW)['collector_coverage']
        self.assertEqual(coverage['declared_asset_count'], 2)
        self.assertEqual(coverage['snapshot_state'], 'INVALID')
        self.assertIsNone(coverage['current_successful_ssh_observation_count'])

    def test_invalid_or_duplicate_declared_id_rejects_registry(self):
        for ids in (['mini', 'mini'], ['mini', '../outside'], ['mini', None]):
            with self.subTest(ids=ids):
                assets(self.root, ids)
                coverage = DIGEST.build(self.root, NOW)['collector_coverage']
                self.assertEqual(coverage['registry_state'], 'INVALID')
                self.assertIsNone(coverage['declared_asset_count'])

    def test_explicit_empty_current_snapshot_and_plan_are_observed_zero(self):
        assets(self.root, [])
        snapshot(self.root, [])
        write(self.root, '.omo/task-pool.json', {'schema_version': 'work-agent.plan/v1', 'imported_at': NOW.isoformat(), 'tasks': []})
        report = DIGEST.build(self.root, NOW)
        coverage = report['collector_coverage']
        self.assertEqual(coverage['declared_asset_count'], 0)
        self.assertEqual(coverage['selected_snapshot_asset_count'], 0)
        self.assertEqual(coverage['current_successful_ssh_observation_count'], 0)
        self.assertEqual(report['materials']['planned_count'], 0)

    def test_partial_and_unregistered_are_separate_from_business_health(self):
        assets(self.root, ['mini', 'studio'])
        snapshot(self.root, [observation('mini'), observation('mbp', 'TIMEOUT')])
        coverage = DIGEST.build(self.root, NOW)['collector_coverage']
        self.assertEqual(coverage['declared_assets_in_selected_snapshot'], 1)
        self.assertEqual(coverage['declared_assets_absent_from_selected_snapshot'], ['studio'])
        self.assertEqual(coverage['selected_assets_absent_from_declaration'], ['mbp'])
        self.assertEqual(coverage['current_successful_ssh_observation_count'], 1)
        self.assertEqual(coverage['business_health'], 'UNKNOWN')

    def test_noncurrent_snapshot_is_not_zero_current_observations(self):
        assets(self.root, ['mini'])
        for delta in (timedelta(days=-2), timedelta(minutes=5)):
            with self.subTest(delta=delta):
                snapshot(self.root, [observation('mini', when=NOW + delta)], when=NOW + delta)
                coverage = DIGEST.build(self.root, NOW)['collector_coverage']
                self.assertEqual(coverage['selected_snapshot_asset_count'], 1)
                self.assertIsNone(coverage['current_successful_ssh_observation_count'])

    def test_rejected_snapshot_does_not_promote_prior_valid_snapshot(self):
        assets(self.root, ['mini'])
        snapshot(self.root, [observation('mini')])
        write(self.root, 'reports/local/fleet/rejected.json', {'not_a_schema': True})
        coverage = DIGEST.build(self.root, NOW)['collector_coverage']
        self.assertEqual(coverage['snapshot_state'], 'INVALID')
        self.assertEqual(coverage['selected_snapshot_asset_count'], 1)
        self.assertIsNone(coverage['current_successful_ssh_observation_count'])

    def test_newer_connection_failure_disqualifies_older_success(self):
        assets(self.root, ['gcp'])
        snapshot(self.root, [observation('gcp', when=NOW - timedelta(minutes=1))])
        write(self.root, 'reports/local/cloud-posture/newer.json', {
            'schema': 'work-agent.cloud-posture/v1', 'observed_at': NOW.isoformat(),
            'observations': [{**observation('gcp', 'TIMEOUT'), 'scope': DIGEST.POSTURE_SCOPE}],
        })
        coverage = DIGEST.build(self.root, NOW)['collector_coverage']
        self.assertEqual(coverage['current_successful_ssh_observation_count'], 0)
        self.assertEqual(coverage['declared_assets_with_current_successful_ssh_observation'], 0)
