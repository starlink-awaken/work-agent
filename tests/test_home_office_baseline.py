"""HOP3 基线离线合同；不执行 SSH、Ansible 任务或真实 Linux 采集。"""
import ast
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import stat
import unittest
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FIXTURE = load('hop3_baseline_inventory_fixtures', ROOT / 'tests/test_home_office_inventory.py')
VERIFY = load('hop3_verify_baseline', ROOT / 'ops/home-office/verify_baseline_candidate.py')
TARGET = load('hop3_target_preflight', ROOT / 'ops/home-office/target_preflight.py')
COLLECTOR = load('hop3_baseline_collect', ROOT / 'ops/home-office/collect_host.py')


class BaselineContract(unittest.TestCase):
    def setUp(self):
        self.fx = FIXTURE.InventoryContract()
        self.fx.setUp()
        self.addCleanup(self.fx.doCleanups)
        self.candidate_path = self.fx.root / 'candidate.json'
        self.candidate = self.fx.render()
        self.save_candidate()

    def save_candidate(self):
        self.candidate_path.write_text(json.dumps(self.candidate))

    def verify(self, **changes):
        args = dict(candidate_path=self.candidate_path, observed_path=self.fx.observed_path,
            evidence_root=self.fx.evidence, anchors_path=self.fx.anchors_path,
            known_hosts_path=self.fx.known_path, max_age_seconds=3600, node='staging-01', now=FIXTURE.NOW)
        args.update(changes)
        return VERIFY.verify_candidate(**args)

    def runtime(self, verified):
        return {**{key: verified['hostvars'][key] for key in VERIFY.CONNECTION_KEYS}, 'overrides': {}}

    def live(self):
        values = {'/etc/machine-id': ' fixture-machine-staging-01\n',
                  '/etc/os-release': 'ID=ubuntu\nVERSION_ID="26.04"\n'}
        types = {'/srv': 'directory', '/srv/apps': 'directory'}
        return TARGET.collect(reader=values.get, classify=lambda p: types.get(p, 'absent'),
            channel=lambda: 'character', environ={'HOP3_VIRT': 'kvm', 'HOP3_VIRT_RC': '0'},
            system='Linux', hostname='stage-target', kernel='6.8.0-generic')

    def test_regenerates_original_sources_and_returns_only_selected_verified_values(self):
        result = self.verify()
        self.assertEqual(result['hostvars'], self.candidate['all']['children']['ubuntu_managed']['hosts']['staging-01'])
        self.assertEqual(result['os_version'], '26.04')
        self.assertNotIn('fixture-machine-staging-01', json.dumps(result))
        self.assertNotIn('identity_verified', json.dumps(result))

    def test_every_candidate_host_is_regenerated_not_only_current_node(self):
        self.fx.add_node('prod-core', 'ubuntu_guest', '10.40.0.11', 'core-target')
        self.fx.trust += '10.40.0.11 ssh-ed25519 ' + self.fx.key + '\n'
        self.fx.refresh()
        self.candidate = self.fx.render(('staging-01', 'prod-core'))
        self.save_candidate()
        self.verify()
        self.candidate['all']['children']['ubuntu_managed']['hosts']['prod-core']['ansible_user'] = 'intruder'
        self.save_candidate()
        with self.assertRaises(VERIFY.renderer.InventoryError):
            self.verify()

    def test_rejects_unexpected_inventory_group_vars_and_host_fields(self):
        for mutation in ('root', 'all_vars', 'group_vars', 'host_var', 'outside_node'):
            with self.subTest(mutation=mutation):
                altered = copy.deepcopy(self.candidate)
                hosts = altered['all']['children']['ubuntu_managed']['hosts']
                if mutation == 'root':
                    altered['_meta'] = {}
                elif mutation == 'all_vars':
                    altered['all']['vars'] = {'ansible_become': True}
                elif mutation == 'group_vars':
                    altered['all']['children']['ubuntu_managed']['vars'] = {}
                elif mutation == 'host_var':
                    hosts['staging-01']['baseline_identity_verified'] = True
                else:
                    hosts['home-mini'] = copy.deepcopy(hosts['staging-01'])
                self.candidate_path.write_text(json.dumps(altered))
                with self.assertRaises(VERIFY.renderer.InventoryError):
                    self.verify()

    def test_rejects_boolean_or_float_equivalence_in_candidate(self):
        for value in (True, 22.0):
            self.candidate['all']['children']['ubuntu_managed']['hosts']['staging-01']['ansible_port'] = value
            self.save_candidate()
            with self.assertRaises(VERIFY.renderer.InventoryError):
                self.verify()

    def test_each_source_tamper_is_rejected(self):
        paths = [self.fx.observed_path, self.fx.anchors_path, self.fx.known_path,
                 self.fx.evidence / 'staging-01.json']
        for path in paths:
            original = path.read_bytes()
            with self.subTest(path=path.name):
                if path == self.fx.observed_path:
                    data = copy.deepcopy(self.fx.observed)
                    data['nodes'][0]['ssh_user'] = 'other'
                    path.write_text(json.dumps(data))
                else:
                    path.write_bytes(original + b'\n')
                with self.assertRaises(VERIFY.renderer.InventoryError):
                    self.verify()
                path.write_bytes(original)

    def test_expired_evidence_and_invalid_explicit_age_refused(self):
        import datetime as dt
        with self.assertRaises(VERIFY.renderer.InventoryError):
            self.verify(now=FIXTURE.NOW + dt.timedelta(seconds=3601))
        for age in (0, -1, float('inf'), float('nan'), True):
            with self.subTest(age=age), self.assertRaises(VERIFY.renderer.InventoryError):
                self.verify(max_age_seconds=age)

    def test_runtime_exact_candidate_passes(self):
        expected = self.verify()
        VERIFY.validate_runtime(expected, self.runtime(expected))

    def test_every_runtime_destination_and_trust_override_refused(self):
        expected = self.verify()
        for key in VERIFY.CONNECTION_KEYS:
            data = self.runtime(expected)
            data[key] = 'other' if key != 'ansible_port' else 2222
            with self.subTest(key=key), self.assertRaises(VERIFY.renderer.InventoryError):
                VERIFY.validate_runtime(expected, data)
        for key in VERIFY.OVERRIDE_KEYS:
            data = self.runtime(expected)
            data['overrides'] = {key: ''}
            with self.subTest(key=key), self.assertRaises(VERIFY.renderer.InventoryError):
                VERIFY.validate_runtime(expected, data)

    def test_runtime_unknown_or_extra_or_boolean_fields_refused(self):
        expected = self.verify()
        for kind in ('missing', 'extra', 'bool', 'null'):
            data = self.runtime(expected)
            if kind == 'missing':
                data.pop('ansible_host')
            elif kind == 'extra':
                data['baseline_identity_verified'] = True
            elif kind == 'null':
                data['overrides'] = None
            else:
                data['ansible_port'] = True
            with self.subTest(kind=kind), self.assertRaises(VERIFY.renderer.InventoryError):
                VERIFY.validate_runtime(expected, data)

    def test_live_match_passes_and_never_outputs_machine_id(self):
        live = self.live()
        VERIFY.validate_live(self.verify(), live)
        self.assertNotIn('fixture-machine-staging-01', json.dumps(live))

    def test_live_identity_os_kernel_pve_and_path_mismatch_refused(self):
        expected = self.verify()
        invalid = {'machine_id_status': 'UNKNOWN', 'machine_id_sha256': None,
            'hostname': 'other-target', 'system': 'Darwin', 'os_status': 'UNKNOWN',
            'os_id': 'debian', 'os_version': '24.04', 'kernel_release': '6.8-pve',
            'pve_etc_type': 'directory', 'pve_binary_type': 'unknown',
            'srv_type': 'symlink', 'apps_type': 'other', 'qga_channel_type': 'absent'}
        for key, value in invalid.items():
            data = self.live()
            data[key] = value
            with self.subTest(key=key), self.assertRaises(VERIFY.renderer.InventoryError):
                VERIFY.validate_live(expected, data)

    def test_live_unknown_null_false_and_wrong_virtualization_refused(self):
        expected = self.verify()
        for virt in ({'output': 'kvm', 'returncode': False}, {'output': 'kvm', 'returncode': None},
                     {'output': 'none', 'returncode': 1}, {'output': 'qemu', 'returncode': 0},
                     {'output': 'kvm', 'returncode': 124}, None):
            data = self.live()
            data['virtualization'] = virt
            with self.subTest(virt=virt), self.assertRaises(VERIFY.renderer.InventoryError):
                VERIFY.validate_live(expected, data)

    def test_live_all_absent_unknown_or_false_reads_fail_closed(self):
        expected = self.verify()
        for key in ('machine_id_status', 'machine_id_sha256', 'hostname', 'system', 'kernel_release',
                    'os_status', 'os_id', 'os_version', 'pve_etc_type', 'pve_binary_type',
                    'srv_type', 'apps_type', 'qga_channel_type'):
            for bad in (None, False, 'unknown'):
                data = self.live()
                data[key] = bad
                with self.subTest(key=key, bad=bad), self.assertRaises(VERIFY.renderer.InventoryError):
                    VERIFY.validate_live(expected, data)

    def test_absent_safe_application_directory_passes(self):
        data = self.live()
        data.update(srv_type='absent', apps_type='absent')
        VERIFY.validate_live(self.verify(), data)

    def test_ops_requires_bare_metal_evidence_and_does_not_require_qga(self):
        self.fx.add_node('ops-01', 'ops', '10.40.0.11', 'ops-target')
        self.fx.trust += '10.40.0.11 ssh-ed25519 ' + self.fx.key + '\n'
        def reader(path, limit=0):
            values = {'/etc/os-release': 'ID=ubuntu\nVERSION_ID="26.04"',
                      '/etc/machine-id': 'fixture-machine-ops-01'}
            return {'status': COLLECTOR._br.STATUS_OK if path in values else COLLECTOR._br.STATUS_MISSING,
                    'text': values.get(path), 'truncated': False}
        bounded_result = {'status': COLLECTOR._br.STATUS_FAILED, 'ran': True,
            'stdout': 'none\n', 'stderr': '', 'returncode': 1, 'output_limit_exceeded': False}
        with mock.patch.object(COLLECTOR._br, 'call_bounded', return_value=(COLLECTOR._br.STATUS_OK, '/fixture/bin/tool')), \
             mock.patch.object(COLLECTOR._br, 'run_bounded', return_value=bounded_result), \
             mock.patch.object(COLLECTOR.platform, 'node', return_value='ops-target'), \
             mock.patch.object(COLLECTOR.platform, 'release', return_value='6.8.0-generic'):
            audit = COLLECTOR.collect('ops-01', reader=reader,
                command_runner=COLLECTOR.run_read_command,
                disk_reader=lambda: (COLLECTOR._br.STATUS_MISSING, None))
        # Exercise the actual producer's nonzero normalization, not a hand-written OK fixture.
        self.assertEqual(audit['commands']['virtualization_context']['status'], 'nonzero')
        self.fx.audits['ops-01'] = audit
        virt = audit['commands']['virtualization_context']
        import datetime as dt
        clock = dt.datetime.fromisoformat(audit['collected_at_utc'])
        self.fx.refresh()
        self.candidate = self.fx.render(('ops-01',), now=clock)
        self.save_candidate()
        expected = self.verify(node='ops-01', now=clock)
        live = self.live()
        live.update(hostname='ops-target', machine_id_sha256=FIXTURE.digest(b'fixture-machine-ops-01'),
                    virtualization={'output': 'none', 'returncode': 1}, qga_channel_type='absent')
        VERIFY.validate_live(expected, live)
        virt['output'] = 'kvm'
        self.fx.refresh()
        self.candidate = self.fx.render(('ops-01',), now=clock)
        self.save_candidate()
        with self.assertRaises(VERIFY.renderer.InventoryError):
            self.verify(node='ops-01', now=clock)

    def test_cli_failure_has_no_partial_output_or_input_values(self):
        self.candidate_path.write_text('{"secret":"fixture-private-token"}')
        out, err = io.StringIO(), io.StringIO()
        args = ['--candidate', str(self.candidate_path), '--observed', str(self.fx.observed_path),
            '--evidence-root', str(self.fx.evidence), '--anchors', str(self.fx.anchors_path),
            '--known-hosts', str(self.fx.known_path), '--max-age-seconds', '3600', '--node', 'staging-01']
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = VERIFY.main(args)
        self.assertEqual(rc, 2)
        self.assertEqual(out.getvalue(), '')
        self.assertNotIn('fixture-private-token', err.getvalue())

    def test_cli_accepts_real_sources_and_requires_live_with_runtime(self):
        args = ['--candidate', str(self.candidate_path), '--observed', str(self.fx.observed_path),
            '--evidence-root', str(self.fx.evidence), '--anchors', str(self.fx.anchors_path),
            '--known-hosts', str(self.fx.known_path), '--max-age-seconds', '1000000000', '--node', 'staging-01']
        expected = self.verify()
        envelope = {'runtime': self.runtime(expected), 'live': self.live()}
        with mock.patch.object(VERIFY, 'read_stdin', return_value=envelope), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(VERIFY.main(args + ['--runtime-stdin', '--check-live']), 0)
        self.assertEqual(json.loads(out.getvalue())['node_id'], 'staging-01')


class TargetAndPlaybookContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / 'ops/home-office/ubuntu-baseline.yml'
        cls.play = yaml.safe_load(cls.path.read_text())[0]

    def test_target_unknown_reads_remain_unknown(self):
        result = TARGET.collect(reader=lambda _: None, classify=lambda _: 'unknown',
            channel=lambda: 'unknown', environ={}, system='Linux', hostname='fixture', kernel='fixture')
        self.assertEqual(result['machine_id_status'], 'UNKNOWN')
        self.assertIsNone(result['machine_id_sha256'])
        self.assertEqual(result['os_status'], 'UNKNOWN')
        self.assertIsNone(result['virtualization']['returncode'])
        self.assertEqual(result['apps_type'], 'unknown')

    def test_target_rejects_duplicate_or_malformed_release_and_timeout_virt(self):
        for release in ('ID=ubuntu\nID=debian\nVERSION_ID=26.04', 'ID="unterminated', None):
            result = TARGET.collect(reader=lambda p: release if p == '/etc/os-release' else 'fixture',
                classify=lambda _: 'absent', channel=lambda: 'absent', environ={'HOP3_VIRT_RC': '124'})
            self.assertEqual(result['os_status'], 'UNKNOWN')
            self.assertIsNone(result['virtualization']['returncode'])

    def test_qga_resolves_normal_udev_link_and_checks_sysfs_name(self):
        fake = Path('/dev/vport1p2')
        with mock.patch.object(TARGET.Path, 'resolve', return_value=fake), \
             mock.patch.object(TARGET.Path, 'stat', return_value=mock.Mock(st_mode=stat.S_IFCHR)), \
             mock.patch.object(TARGET, 'read_text', return_value='org.qemu.guest_agent.0\n'):
            self.assertEqual(TARGET.guest_channel(), 'character')
        with mock.patch.object(TARGET.Path, 'resolve', return_value=Path('/dev/null')):
            self.assertEqual(TARGET.guest_channel(), 'unknown')

    def test_target_is_stdlib_only_no_subprocess_or_configuration_writes(self):
        tree = ast.parse((ROOT / 'ops/home-office/target_preflight.py').read_text())
        imports = {n.names[0].name for n in ast.walk(tree) if isinstance(n, ast.Import)}
        self.assertNotIn('subprocess', imports)
        self.assertNotIn('socket', imports)
        text = (ROOT / 'ops/home-office/target_preflight.py').read_text()
        for forbidden in ('.write_text(', '.write_bytes(', 'os.system(', 'Popen(', 'requests.'):
            self.assertNotIn(forbidden, text)

    def test_play_starts_without_facts_or_escalation(self):
        self.assertIs(self.play['gather_facts'], False)
        self.assertNotIn('become', self.play)
        self.assertEqual(self.play['serial'], 1)
        self.assertIs(self.play['any_errors_fatal'], True)
        tasks = self.play['tasks']
        self.assertIn('ansible.builtin.command', tasks[0])
        self.assertIn('ansible.builtin.raw', tasks[1])
        self.assertIn('ansible.builtin.command', tasks[2])
        for task in tasks[:3]:
            self.assertIs(task['become'], False)
            self.assertIs(task['check_mode'], False)
            self.assertIs(task['changed_when'], False)
        self.assertEqual(tasks[0]['delegate_to'], 'localhost')
        self.assertEqual(tasks[2]['delegate_to'], 'localhost')
        self.assertIn('--check-live', tasks[2]['ansible.builtin.command']['argv'])

    def test_raw_only_read_probe_is_bounded_and_uses_fixed_controller_source(self):
        raw = self.play['tasks'][1]['ansible.builtin.raw']
        for required in ('test -x /usr/bin/timeout', 'test -x /usr/bin/python3',
                         '/usr/bin/timeout -k 1 5 /usr/bin/systemd-detect-virt',
                         '/usr/bin/timeout -k 1 10 /usr/bin/python3', "playbook_dir ~ '/target_preflight.py'"):
            self.assertIn(required, raw)
        for forbidden in ('apt ', 'sudo', 'ssh ', 'curl ', 'systemctl', '/etc/network'):
            self.assertNotIn(forbidden, raw)
        self.assertIn('/usr/bin/systemd-detect-virt 2>&1', raw)
        self.assertNotIn('2>/dev/null', raw)

    def test_verifier_paths_and_source_arguments_are_explicit(self):
        args = self.play['vars']['hop3_verifier_argv']
        self.assertEqual(args[0], '{{ ansible_playbook_python }}')
        self.assertEqual(args[1], '-B')
        self.assertEqual(args[2], '{{ playbook_dir }}/verify_baseline_candidate.py')
        for flag in ('--candidate', '--observed', '--evidence-root', '--anchors', '--known-hosts', '--max-age-seconds', '--node'):
            self.assertIn(flag, args)
        self.assertEqual(set(self.play['vars']['hop3_override_keys']), set(VERIFY.OVERRIDE_KEYS))
        self.assertIn('hostvars[inventory_hostname]', json.dumps(self.play['vars']['hop3_runtime']))

    def test_mutation_block_is_skipped_as_a_whole_in_check_mode(self):
        block = self.play['tasks'][-1]
        self.assertEqual(block['when'], 'not ansible_check_mode')
        self.assertIs(block['become'], True)
        for task in block['block']:
            self.assertNotIn('check_mode', task)
        self.assertNotIn('ansible.builtin.apt', json.dumps(self.play['tasks'][:-1]))

    def test_directory_creation_does_not_modify_existing_metadata(self):
        tasks = self.play['tasks'][-1]['block']
        mkdir = next(t for t in tasks if 'ansible.builtin.file' in t)
        self.assertEqual(mkdir['when'], 'not hop3_apps_now.stat.exists')
        self.assertEqual(mkdir['ansible.builtin.file'], {'path': '/srv/apps', 'state': 'directory',
            'owner': 'root', 'group': 'root', 'mode': '0750', 'follow': False})
        stats = [t['ansible.builtin.stat'] for t in tasks if 'ansible.builtin.stat' in t]
        self.assertTrue(all(s['follow'] is False for s in stats))
        self.assertIn({'path': '/srv', 'follow': False}, stats)

    def test_only_minimal_packages_and_guest_specific_service_are_mutated(self):
        tasks = self.play['tasks'][-1]['block']
        apt = [t for t in tasks if 'ansible.builtin.apt' in t]
        self.assertEqual(apt[0]['ansible.builtin.apt']['name'], ['ca-certificates', 'curl', 'python3'])
        self.assertEqual(apt[1]['ansible.builtin.apt']['name'], 'qemu-guest-agent')
        self.assertIn("== 'ubuntu_guest'", apt[1]['when'])
        services = [t for t in tasks if 'ansible.builtin.systemd_service' in t]
        self.assertEqual(len(services), 1)
        self.assertIn("== 'ubuntu_guest'", services[0]['when'])
        for forbidden in ('docker', 'reboot', 'ufw', 'iptables', 'parted', 'mkfs'):
            self.assertNotIn(forbidden, self.path.read_text().lower())

    def test_postconditions_preserve_metadata_and_require_active_guest_service(self):
        tasks = self.play['tasks'][-1]['block']
        assertions = [t for t in tasks if 'ansible.builtin.assert' in t]
        directory = next(t for t in assertions if 'final directory' in t['name'])
        predicates = '\n'.join(directory['ansible.builtin.assert']['that'])
        for attribute in ('uid', 'gid', 'mode'):
            self.assertIn('hop3_final_apps.stat.' + attribute + ' == hop3_apps_now.stat.' + attribute, predicates)
        service = next(t for t in assertions if 'guest-agent service' in t['name'])
        self.assertIn('ActiveState=active', service['ansible.builtin.assert']['that'][0])
        self.assertIn("== 'ubuntu_guest'", service['when'])


if __name__ == '__main__':
    unittest.main()
