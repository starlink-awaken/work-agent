"""Hermetic local evidence, identity and SSH trust contracts for HOP3 inventory."""
import base64
import contextlib
import copy
import datetime as dt
import hashlib
import hmac
import importlib.util
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('hop3_inventory', ROOT / 'ops/home-office/render_inventory.py')
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)
NOW = dt.datetime(2026, 11, 7, 0, 0, tzinfo=dt.timezone.utc)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def ssh_key(byte=1):
    def field(x):
        return struct.pack('>I', len(x)) + x
    raw = field(b'ssh-ed25519') + field(bytes([byte]) * 32)
    return base64.b64encode(raw).decode(), 'SHA256:' + base64.b64encode(hashlib.sha256(raw).digest()).decode().rstrip('=')


class InventoryContract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.evidence = self.root / 'evidence'
        self.evidence.mkdir()
        self.anchors_path = self.root / 'anchors.json'
        self.known_path = self.root / 'known_hosts'
        self.observed_path = self.root / 'observed.json'
        self.key, self.fp = ssh_key()
        self.trust = '10.40.0.10 ssh-ed25519 ' + self.key + '\n'
        self.anchors = {'schema_version': 'work-agent.machine-anchors/v1', 'anchors': []}
        self.observed = {'schema_version': 2, 'nodes': []}
        self.audits = {}
        self.add_node('staging-01', 'ubuntu_guest', '10.40.0.10', 'stage-target')
        self.refresh()

    def add_node(self, node_id, kind, addr, hostname):
        machine_id = 'fixture-machine-' + node_id
        self.anchors['anchors'].append({'anchor_id': node_id + '-anchor', 'hostname': hostname,
                                       'identity': {'kind': 'machine_id', 'value': machine_id}})
        self.observed['nodes'].append({'node_id': node_id, 'node_kind': kind, 'management_address': addr,
            'actual_hostname': hostname, 'ssh_user': 'operator', 'os_id': 'ubuntu', 'os_version': '26.04',
            'anchor_id': node_id + '-anchor', 'audit_file': node_id + '.json', 'ssh_host_key_sha256': self.fp})
        self.audits[node_id] = {'schema_version': 1, 'read_only_inventory': True, 'logical_role': node_id,
            'actual_hostname': hostname, 'collected_at_utc': NOW.isoformat(), 'kernel_release': '6.8.0-generic',
            'os_release': {'ID': 'ubuntu', 'VERSION_ID': '26.04'},
            'read_status': {'os_release': {'status': 'OK', 'truncated': False}, 'machine_id': {'status': 'OK', 'truncated': False}},
            'identity_hint': {'status': 'OK', 'machine_id_sha256': digest(machine_id.encode()), 'identity_verified': False},
            'commands': {'virtualization_context': {'status': 'ok', 'read_status': 'OK', 'returncode': 0,
                                                  'truncated': False, 'output': 'kvm'}}}

    def refresh(self, crlf=False):
        for node in self.observed['nodes']:
            if node['node_id'] in self.audits:
                raw = json.dumps(self.audits[node['node_id']], indent=2).encode()
                if crlf:
                    raw = raw.replace(b'\n', b'\r\n')
                (self.evidence / (node['node_id'] + '.json')).write_bytes(raw)
                node['audit_sha256'] = digest(raw)
        self.anchors_path.write_bytes(json.dumps(self.anchors).encode())
        self.known_path.write_bytes(self.trust.encode())
        self.observed['anchors_sha256'] = digest(self.anchors_path.read_bytes())
        self.observed['known_hosts_sha256'] = digest(self.known_path.read_bytes())
        self.observed_path.write_text(json.dumps(self.observed))

    def render(self, selected=('staging-01',), **kwargs):
        return MOD.build_inventory(self.observed, selected, evidence_root=self.evidence,
            anchors_path=self.anchors_path, known_hosts_path=self.known_path,
            max_age_seconds=kwargs.pop('max_age_seconds', 3600), now=kwargs.pop('now', NOW), **kwargs)

    def rejected(self, selected=('staging-01',), **kwargs):
        with self.assertRaises(MOD.InventoryError):
            self.render(selected, **kwargs)

    def test_valid_guest_and_fixed_output_fields(self):
        hosts = self.render()['all']['children']['ubuntu_managed']['hosts']
        self.assertEqual(set(hosts), {'staging-01'})
        host = hosts['staging-01']
        self.assertEqual(host['ansible_host'], '10.40.0.10')
        self.assertEqual(host['inventory_audit_sha256'], self.observed['nodes'][0]['audit_sha256'])
        for value in ('StrictHostKeyChecking=yes', 'UpdateHostKeys=no', 'GlobalKnownHostsFile=/dev/null',
                      'BatchMode=yes', 'UserKnownHostsFile=', '-F /dev/null'):
            self.assertIn(value, host['ansible_ssh_common_args'])
        self.assertNotIn('baseline_identity_verified', host)

    def test_valid_ops_and_multiple_nodes(self):
        self.add_node('ops-01', 'ops', '10.40.0.11', 'ops-target')
        self.audits['ops-01']['commands'] = {}
        self.trust += '10.40.0.11 ssh-ed25519 ' + self.key + '\n'
        self.refresh()
        hosts = self.render(('staging-01', 'ops-01'))['all']['children']['ubuntu_managed']['hosts']
        self.assertEqual(len(hosts), 2)

    def test_selected_nodes_cannot_share_anchor_or_cloned_machine_identity(self):
        self.add_node('ops-01', 'ops', '10.40.0.11', 'ops-target')
        self.trust += '10.40.0.11 ssh-ed25519 ' + self.key + '\n'
        node = self.observed['nodes'][1]
        audit = self.audits['ops-01']
        # Distinct source anchors can still contain the same cloned machine-id.
        self.anchors['anchors'][1]['identity']['value'] = self.anchors['anchors'][0]['identity']['value']
        audit['identity_hint']['machine_id_sha256'] = self.audits['staging-01']['identity_hint']['machine_id_sha256']
        self.refresh()
        self.rejected(('staging-01', 'ops-01'))
        # A second management address must not disguise reuse of one anchor.
        node['anchor_id'] = self.observed['nodes'][0]['anchor_id']
        node['actual_hostname'] = 'stage-target'
        audit['actual_hostname'] = 'stage-target'
        self.refresh()
        self.rejected(('staging-01', 'ops-01'))

    def test_plain_ipv6_dns_and_nondefault_port_pins(self):
        for addr in ('fd12::10', 'node.office.internal'):
            with self.subTest(addr=addr):
                self.observed['nodes'][0]['management_address'] = addr
                self.observed['nodes'][0]['ssh_port'] = 2222
                self.trust = '[{}]:2222 ssh-ed25519 {}\n'.format(addr, self.key)
                self.refresh()
                host = self.render()['all']['children']['ubuntu_managed']['hosts']['staging-01']
                self.assertEqual(host['ansible_port'], 2222)

    def test_hashed_known_host_works_for_actual_port_token(self):
        self.observed['nodes'][0]['ssh_port'] = 2222
        token = '[10.40.0.10]:2222'
        salt = b'fixture-salt'
        hashed = hmac.new(salt, token.encode(), hashlib.sha1).digest()
        self.trust = '|1|{}|{} ssh-ed25519 {}\n'.format(base64.b64encode(salt).decode(), base64.b64encode(hashed).decode(), self.key)
        self.refresh()
        self.render()
        self.observed['nodes'][0]['ssh_port'] = 22
        self.rejected()

    def test_raw_crlf_bytes_are_hashed_without_newline_normalization(self):
        self.refresh(crlf=True)
        self.render()
        raw = self.anchors_path.read_bytes().replace(b'{', b'{\r\n', 1)
        self.anchors_path.write_bytes(raw)
        self.observed['anchors_sha256'] = digest(raw)
        self.render()

    def test_unknown_reserved_and_wrong_kind_targets_refused(self):
        for target in ('surprise', 'app-hv-01', 'bot-05', 'studio-a'):
            with self.subTest(target=target):
                self.observed['nodes'][0]['node_id'] = target
                self.rejected((target,))
        self.observed['nodes'][0]['node_id'] = 'staging-01'
        self.observed['nodes'][0]['node_kind'] = 'ops'
        self.rejected()

    def test_explicit_selection_and_unique_nodes_required(self):
        self.rejected(())
        self.rejected(('staging-01', 'staging-01'))
        self.observed['nodes'].append(copy.deepcopy(self.observed['nodes'][0]))
        self.rejected()

    def test_duplicate_target_address_with_unselected_pve_is_rejected(self):
        self.observed['nodes'].append({'node_id': 'exec-host-01', 'management_address': '10.40.0.10'})
        self.rejected()

    def test_missing_and_duplicate_json_fields_refused(self):
        for raw in (b'{}', b'[]', b'{"schema_version":2,"schema_version":2}', b'{"n":NaN}'):
            with self.subTest(raw=raw):
                if raw == b'{}':
                    with self.assertRaises(MOD.InventoryError):
                        MOD.build_inventory(MOD.parse_json(raw), ['staging-01'], evidence_root=self.evidence,
                            anchors_path=self.anchors_path, known_hosts_path=self.known_path, max_age_seconds=1, now=NOW)
                else:
                    with self.assertRaises(MOD.InventoryError):
                        MOD.parse_json(raw)
        self.observed['schema_version'] = True
        self.rejected()

    def test_report_and_authority_digest_tampering_refused(self):
        for key in ('anchors_sha256', 'known_hosts_sha256'):
            old = self.observed[key]
            self.observed[key] = '0' * 64
            self.rejected()
            self.observed[key] = old
        self.observed['nodes'][0]['audit_sha256'] = '0' * 64
        self.rejected()
        self.observed['nodes'][0]['audit_sha256'] = 'not-a-hash'
        self.rejected()

    def test_anchor_identity_hostname_and_type_must_agree(self):
        original = copy.deepcopy(self.anchors)
        for field, value in [('hostname', 'different-host'), ('identity', {'kind': 'io_platform_uuid', 'value': 'fixture'}),
                             ('identity', {'kind': 'machine_id', 'value': 'different-id'})]:
            self.anchors = copy.deepcopy(original)
            self.anchors['anchors'][0][field] = value
            self.refresh()
            self.rejected()
        self.anchors = original
        self.observed['nodes'][0]['anchor_id'] = 'missing'
        self.refresh()
        self.rejected()

    def test_report_identity_role_os_and_read_state_must_agree(self):
        baseline = copy.deepcopy(self.audits['staging-01'])
        mutations = [lambda a: a.update(logical_role='prod-core'), lambda a: a.update(actual_hostname='other-host'),
                     lambda a: a['identity_hint'].update(machine_id_sha256='0' * 64),
                     lambda a: a['os_release'].update(ID='debian'),
                     lambda a: a['read_status']['machine_id'].update(status='MISSING'),
                     lambda a: a['read_status']['os_release'].update(truncated=True)]
        for mutate in mutations:
            self.audits['staging-01'] = copy.deepcopy(baseline)
            mutate(self.audits['staging-01'])
            self.refresh()
            self.rejected()

    def test_stale_future_naive_and_invalid_timestamp_refused(self):
        for stamp in ((NOW - dt.timedelta(seconds=3601)).isoformat(), (NOW + dt.timedelta(seconds=1)).isoformat(),
                      '2026-11-07T00:00:00', 'bad'):
            self.audits['staging-01']['collected_at_utc'] = stamp
            self.refresh()
            self.rejected()

    def test_age_policy_is_explicit_positive_finite_and_inclusive(self):
        self.audits['staging-01']['collected_at_utc'] = (NOW - dt.timedelta(seconds=3600)).isoformat()
        self.refresh()
        self.render()
        for value in (0, -1, True, float('nan'), float('inf')):
            self.rejected(max_age_seconds=value)

    def test_virtualization_and_pve_rejection(self):
        base = copy.deepcopy(self.audits['staging-01'])
        for value in ('docker', None):
            self.audits['staging-01'] = copy.deepcopy(base)
            self.audits['staging-01']['commands']['virtualization_context']['output'] = value
            self.refresh()
            self.rejected()
        self.audits['staging-01'] = copy.deepcopy(base)
        self.audits['staging-01']['commands']['virtualization_context']['returncode'] = False
        self.refresh()
        self.rejected()
        for update in ({'kernel_release': '6.8.12-pve'}, {'commands': {'pve_version': {'status': 'ok'}}}):
            self.audits['staging-01'] = copy.deepcopy(base)
            self.audits['staging-01'].update(update)
            self.refresh()
            self.rejected()

    def test_revoked_ca_conflicting_and_wrong_key_are_refused(self):
        other_key, _ = ssh_key(2)
        for trust in ('@revoked 10.40.0.10 ssh-ed25519 ' + self.key,
                      '@cert-authority 10.40.0.10 ssh-ed25519 ' + self.key,
                      '10.40.0.10 ssh-ed25519 ' + other_key,
                      '10.40.0.10 ssh-ed25519 ' + self.key + '\n10.40.0.10 ssh-ed25519 ' + other_key):
            self.trust = trust + '\n'
            self.refresh()
            self.rejected()

    def test_key_header_malformed_and_wildcard_trust_not_accepted(self):
        for trust in ('10.40.0.10 ssh-rsa ' + self.key, '*.internal ssh-ed25519 ' + self.key,
                      '10.40.0.10 ssh-ed25519 AAAA', '* ssh-ed25519 ' + self.key):
            self.trust = trust + '\n'
            self.refresh()
            self.rejected()

    def test_addresses_users_ports_and_ansible_injection_rejected(self):
        node = self.observed['nodes'][0]
        for bad in ('127.0.0.1', '::ffff:127.0.0.1', '192.0.2.1', '2001:db8::1', '0177.0.0.1',
                    '0x7f000001', '-oProxyCommand=x', 'example.com', 'node.invalid', '10.1.1.1 -p 22'):
            old = node['management_address']; node['management_address'] = bad
            self.rejected(); node['management_address'] = old
        for bad in ('root -o x', '-oProxyCommand', 'a\nb'):
            node['ssh_user'] = bad
            self.rejected()
        node['ssh_user'] = 'operator'
        for bad in (True, 0, 65536, '22'):
            node['ssh_port'] = bad
            self.rejected()
        node['ssh_port'] = 22
        node['ansible_connection'] = 'local'
        self.rejected()

    def test_evidence_escape_symlink_and_nonregular_file_refused(self):
        node = self.observed['nodes'][0]
        for bad in ('../outside.json', str(self.evidence / 'staging-01.json'), 'sub\\file', 'x:y'):
            node['audit_file'] = bad
            self.rejected()
        link = self.evidence / 'link.json'
        link.symlink_to(self.evidence / 'staging-01.json')
        node['audit_file'] = 'link.json'
        self.rejected()
        node['audit_file'] = '.'
        self.rejected()

    def test_unreadable_and_oversized_inputs_refused(self):
        self.known_path.unlink()
        self.rejected()
        self.refresh()
        self.known_path.write_bytes(b'x' * (MOD.LIMIT + 1))
        self.rejected()

    def test_ssh_trust_paths_with_expansion_or_split_syntax_refused(self):
        for name in ('known hosts', 'known\"hosts', "known'hosts", 'known%h', 'known\\hosts'):
            with self.subTest(name=name):
                previous = self.known_path
                self.known_path = self.root / name
                self.refresh()
                self.rejected()
                self.known_path = previous

    def test_boolean_verification_flags_are_not_required_or_sufficient(self):
        self.observed['nodes'][0]['identity_verified'] = False
        self.observed['nodes'][0]['ssh_host_key_verified'] = False
        self.render()
        self.observed['nodes'][0]['identity_verified'] = True
        self.observed['nodes'][0]['ssh_host_key_verified'] = True
        self.observed['nodes'][0]['audit_sha256'] = None
        self.rejected()

    def test_cli_only_stdout_no_output_option_and_no_partial_failure(self):
        argv = ['--observed', str(self.observed_path), '--node', 'staging-01', '--evidence-root', str(self.evidence),
                '--anchors', str(self.anchors_path), '--known-hosts', str(self.known_path), '--max-age-seconds', '3600']
        self.audits['staging-01']['collected_at_utc'] = dt.datetime.now(dt.timezone.utc).isoformat()
        self.refresh()
        names_before = sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*'))
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(MOD.main(argv), 0)
        self.assertEqual(set(json.loads(out.getvalue())['all']['children']['ubuntu_managed']['hosts']), {'staging-01'})
        self.assertEqual(sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*')), names_before)
        out = io.StringIO()
        with mock.patch.object(MOD, 'build_inventory', side_effect=MOD.InventoryError('fixture raw secret')), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(MOD.main(argv), 2)
        self.assertEqual(out.getvalue(), '')
        self.assertNotIn('fixture raw secret', err.getvalue())
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            MOD.main(argv + ['--output', str(self.root / 'unsafe')])


if __name__ == '__main__':
    unittest.main()
