"""Synthetic contracts only: no fixture claims to observe a host or nft execution."""
import copy
from datetime import datetime, timezone, timedelta
import importlib.util
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
PINS = {
    'nft_version': '1.1.3',
    'nft_man_sha256': '4e7aec38c118e2426470113758865c16d08c4de9b7fb562c211df11d0ea7f23b',
    'json_man_sha256': '64837e17407dbe43f8856f24b737a2129798dd5383a4882b22ec142590e0d38a',
    'manual_evidence_sha256': 'dab403b44034893e2cde170bc09efbd2605b2907748d6470bd2dc6296b76875d',
    'bot01_native_schema_sha256': 'b562b21671222bc9142129823b2cd247da635bcf46e470cd33b85d829f848461',
    'independent_review_sha256': '7f08e2347bfe662da26113f250cf4d5830036c3f0cdd1a5629411ee138d00609',
    'bot02_native_schema_sha256': 'b562b21671222bc9142129823b2cd247da635bcf46e470cd33b85d829f848461',
    'bot02_independent_review_sha256': '78d915be1582bdc5bfc4504feccce57895b81c7e01ad49f94eece11fa3ce98dc',
    'nft_binary_sha256': '57bdb96c8a48844ddd6dd469c267cda951b9a466be93d254c928891ed8c3b7f0',
}
NOW = '2026-10-21T00:05:00Z'
MACHINES = {
    'bot01': '7f81d08a2d245c91937f203b854516563a3fd0753c9b9c3d66fa351bc52ce716',
    'bot02': '371d7478ef64036911a6bb36858b7992294924803ee188d11a148e9f46b1209a',
}


def fixtures(target='bot01'):
    binding = dict(target=target, machine_id_sha256=MACHINES[target],
                   boot_id_sha256='b' * 64, source_sha256='a' * 64,
                   operation_id='c' * 32, expected_uid=999, expected_gid=999,
                   validated_at='2026-10-21T00:05:00Z', basis=copy.deepcopy(PINS))
    observation = dict(target=target, machine_id_sha256=MACHINES[target],
                       boot_id_sha256='b' * 64, source_sha256='a' * 64,
                       observed_at='2026-10-21T00:00:00Z', euid=0,
                       basis=copy.deepcopy(PINS),
                       accounts=[dict(name='omo-public', uid=999, gid=999,
                                      home='/var/lib/omo-public', shell='/usr/sbin/nologin',
                                      password_state='L', groups=[dict(name='omo-public', gid=999)])],
                       thread_scan=dict(complete=True, errors=[], target_uid=999,
                                        method='proc-task-status-four-uids',
                                        counts=dict(real=0, effective=0, saved=0, filesystem=0)),
                       table_list=dict(complete=True, rc=0, errors=[], tables=[]))
    return binding, observation


def listing(contract, packets=0, byte_count=0):
    """Independent shape from the pinned historical bot01 JSON output schema."""
    comments = contract['comments']
    return {'nftables': [
        {'metainfo': {'version': '1.1.3', 'release_name': 'Commodore Bullmoose #4',
                      'json_schema_version': 1}},
        {'table': {'family': 'inet', 'name': 'omo_public_egress_v1',
                   'handle': 1, 'comment': comments['table']}},
        {'chain': {'family': 'inet', 'table': 'omo_public_egress_v1', 'name': 'output',
                   'handle': 1, 'comment': comments['chain'], 'type': 'filter',
                   'hook': 'output', 'prio': -10, 'policy': 'accept'}},
        {'rule': {'family': 'inet', 'table': 'omo_public_egress_v1', 'chain': 'output',
                  'handle': 2, 'comment': comments['rule'], 'expr': [
                      {'match': {'op': '==', 'left': {'meta': {'key': 'skuid'}}, 'right': 999}},
                      {'counter': {'packets': packets, 'bytes': byte_count}}, {'drop': None}]}}]}


class GuardContractTests(unittest.TestCase):
    def setUp(self):
        source = ROOT / 'ops/unit/egress_guard.py'
        self.assertTrue(source.is_file(), 'pure egress contract implementation is missing')
        spec = importlib.util.spec_from_file_location('egress_guard', source)
        self.guard = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.guard)
        self.binding, self.observation = fixtures()

    def reject(self, call, code=None):
        with self.assertRaises(self.guard.GuardRefusal) as caught:
            call()
        self.assertRegex(caught.exception.code, r'^[A-Z_]+$')
        if code:
            self.assertEqual(caught.exception.code, code)

    def contract(self):
        return self.guard.build_contract(self.binding, self.observation, now=NOW)

    def parse(self, obj, contract=None):
        return self.guard.parse_owned_table(json.dumps(obj), contract or self.contract())

    def test_positive_identity_both_fixed_hosts_and_boundary_age(self):
        for target in MACHINES:
            b, o = fixtures(target)
            self.assertIsNone(self.guard.validate_identity(o, b, now=NOW))
            self.assertEqual(self.guard.build_contract(b, o, now=NOW)['binding'], b)

    def test_now_is_required_trusted_input_and_old_snapshot_does_not_refresh(self):
        for now in (None, True, '', '2026-10-21T00:05:00+01:00',
                    datetime(2026, 10, 21, 0, 5),
                    datetime(2026, 10, 21, 0, 5, tzinfo=timezone(timedelta(hours=1)))):
            self.reject(lambda: self.guard.build_contract(self.binding, self.observation, now=now), 'TIME')
        for call in (self.guard.validate_identity,):
            with self.assertRaises(TypeError):
                call(self.observation, self.binding)
        with self.assertRaises(TypeError):
            self.guard.build_contract(self.binding, self.observation)
        self.guard.validate_identity(self.observation, self.binding,
                                     now=datetime(2026, 10, 21, 0, 5, tzinfo=timezone.utc))
        self.reject(lambda: self.guard.build_contract(
            self.binding, self.observation, now='2026-10-21T00:10:01Z'), 'TIME')
        original = copy.deepcopy((self.binding, self.observation))
        contract = self.contract()
        raw = json.dumps(listing(contract))
        self.guard.parse_owned_table(raw, contract)
        self.assertEqual((self.binding, self.observation), original)
        self.assertEqual(contract, self.contract())
        contract['binding']['basis']['nft_version'] = 'changed'
        self.assertEqual((self.binding, self.observation), original)

    def test_binding_rejects_schema_unknown_empty_bool_bad_identity_and_time(self):
        cases = [('target', 'bot03'), ('machine_id_sha256', 'f' * 64),
                 ('boot_id_sha256', ''), ('source_sha256', 'UNKNOWN'),
                 ('operation_id', 'C' * 32), ('expected_uid', True), ('expected_gid', 0),
                 ('expected_uid', 1.0), ('validated_at', '2026-10-21T00:05:00+01:00'),
                 ('validated_at', '2026-02-30T00:05:00Z'),
                 ('validated_at', '2026-10-21T00:05:00'),
                 ('validated_at', '2026-10-21T00:05:01Z'), ('general_atomicity', True)]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                b = copy.deepcopy(self.binding)
                b[key] = value
                self.reject(lambda: self.guard.build_contract(b, self.observation, now=NOW))
        for key in self.binding:
            b = copy.deepcopy(self.binding)
            del b[key]
            self.reject(lambda: self.guard.build_contract(b, self.observation, now=NOW))

    def test_observation_rejects_wrong_target_host_boot_source_privilege_and_age(self):
        for key, value in [('target', 'bot02'), ('machine_id_sha256', 'd' * 64),
                           ('boot_id_sha256', 'd' * 64), ('source_sha256', 'd' * 64),
                           ('euid', False), ('euid', 1),
                           ('observed_at', '2026-10-20T23:59:59Z'),
                           ('observed_at', '2026-10-21T00:05:01Z'),
                           ('observed_at', None), ('permission', 'denied')]:
            with self.subTest(key=key, value=value):
                o = copy.deepcopy(self.observation)
                o[key] = value
                self.reject(lambda: self.guard.validate_identity(o, self.binding, now=NOW))
        for key in self.observation:
            o = copy.deepcopy(self.observation)
            del o[key]
            self.reject(lambda: self.guard.validate_identity(o, self.binding, now=NOW))

    def test_pinned_basis_requires_every_pin_in_both_inputs(self):
        for input_name in ('binding', 'observation'):
            for field in PINS:
                b, o = fixtures()
                data = b if input_name == 'binding' else o
                data['basis'][field] = 'UNKNOWN'
                self.reject(lambda: self.guard.build_contract(b, o, now=NOW), 'BASIS')
            b, o = fixtures()
            (b if input_name == 'binding' else o)['basis']['general_atomicity'] = True
            self.reject(lambda: self.guard.build_contract(b, o, now=NOW))

    def test_account_requires_exact_identity_unique_primary_group_no_extras(self):
        for key, value in [('name', 'omo_public'), ('uid', True), ('uid', 1000),
                           ('gid', 1000), ('home', '/home/omo-public'), ('shell', '/bin/sh'),
                           ('password_state', 'P'), ('groups', []),
                           ('groups', [{'name': 'omo-public', 'gid': 999}] * 2),
                           ('groups', [{'name': 'sudo', 'gid': 999}]),
                           ('groups', [{'name': 'omo-public', 'gid': True}]),
                           ('unknown', 0)]:
            with self.subTest(key=key, value=value):
                o = copy.deepcopy(self.observation)
                o['accounts'][0][key] = value
                self.reject(lambda: self.guard.validate_identity(o, self.binding, now=NOW))
        for accounts in ([], self.observation['accounts'] * 2, 'READY'):
            o = copy.deepcopy(self.observation)
            o['accounts'] = accounts
            self.reject(lambda: self.guard.validate_identity(o, self.binding, now=NOW))

    def test_all_four_uid_thread_counts_and_completeness_fail_closed(self):
        for key in self.observation['thread_scan']['counts']:
            for value in (1, True, -1, '0', None):
                o = copy.deepcopy(self.observation)
                o['thread_scan']['counts'][key] = value
                self.reject(lambda: self.guard.validate_identity(o, self.binding, now=NOW))
        for key, value in [('complete', False), ('complete', 1), ('errors', ['permission']),
                           ('target_uid', 1000), ('target_uid', True), ('method', 'leaders-only'),
                           ('counts', {}), ('unknown', 0)]:
            o = copy.deepcopy(self.observation)
            o['thread_scan'][key] = value
            self.reject(lambda: self.guard.validate_identity(o, self.binding, now=NOW))

    def test_complete_table_inventory_and_all_family_name_conflicts(self):
        for family in ('inet', 'ip', 'ip6', 'arp', 'bridge', 'netdev'):
            o = copy.deepcopy(self.observation)
            o['table_list']['tables'] = [{'family': family, 'name': 'omo_public_egress_v1'}]
            self.reject(lambda: self.guard.validate_identity(o, self.binding, now=NOW), 'TABLE_CONFLICT')
        for key, value in [('complete', False), ('complete', 1), ('rc', True), ('rc', 1),
                           ('errors', ['EPERM']), ('tables', 'READY'), ('owner', 'READY'),
                           ('tables', [{'family': 'unknown', 'name': 'other'}]),
                           ('tables', [{'family': 'inet', 'name': ''}]),
                           ('tables', [{'family': 'inet', 'name': 'other'}] * 2)]:
            o = copy.deepcopy(self.observation)
            o['table_list'][key] = value
            self.reject(lambda: self.guard.validate_identity(o, self.binding, now=NOW))
        self.observation['table_list']['tables'] = [{'family': 'ip', 'name': 'unrelated'}]
        self.guard.validate_identity(self.observation, self.binding, now=NOW)

    def test_contract_semantics_and_digest_bindings_are_deterministic(self):
        c = self.contract()
        self.assertEqual(c, self.contract())
        self.assertEqual(c['semantics'], dict(family='inet', table='omo_public_egress_v1',
                                             chain='output', type='filter', hook='output',
                                             priority=-10, policy='accept', uid=999,
                                             expression='meta-skuid-eq-counter-drop'))
        self.assertEqual(len(set(c['comments'].values())), 3)
        for comment in c['comments'].values():
            self.assertRegex(comment, r'^omo-egress-v1-(table|chain|rule)-[0-9a-f]{64}$')
        for key in ('boot_id_sha256', 'source_sha256', 'operation_id', 'expected_uid', 'expected_gid'):
            b, o = fixtures()
            if key.startswith('expected_'):
                b[key] += 1
                field = key.removeprefix('expected_')
                o['accounts'][0][field] += 1
                if field == 'uid':
                    o['thread_scan']['target_uid'] += 1
                else:
                    o['accounts'][0]['groups'][0]['gid'] += 1
            else:
                b[key] = 'd' * len(b[key])
                if key in o:
                    o[key] = b[key]
            self.assertNotEqual(self.guard.build_contract(b, o, now=NOW)['comments'], c['comments'])
        b, o = fixtures('bot02')
        self.assertNotEqual(self.guard.build_contract(b, o, now=NOW)['comments'], c['comments'])
        self.assertNotIn('general_atomicity', json.dumps(c))

    def test_owned_table_positive_and_counter_growth_and_dynamic_handles(self):
        c = self.contract()
        raw = listing(c)
        first = self.parse(raw)
        self.assertEqual(first, dict(table_handle=1, chain_handle=1, rule_handle=2, packets=0, bytes=0))
        raw['nftables'][3]['rule']['expr'][1]['counter'] = dict(packets=9, bytes=1024)
        raw['nftables'][3]['rule']['handle'] = 17
        self.assertEqual(self.parse(raw), dict(table_handle=1, chain_handle=1, rule_handle=17,
                                              packets=9, bytes=1024))
        self.assertEqual(c, self.contract())
        self.assertEqual(self.parse({'nftables': listing(c)['nftables'][1:]}), first)

    def test_json_text_requires_unique_keys_finite_numbers_and_complete_root(self):
        c = self.contract()
        for raw in ('', '{}', 'null', '{"nftables":[],"nftables":[]}',
                    '{"nftables":[],"x":0}', '{"nftables":NaN}',
                    '{"nftables":Infinity}', json.dumps(listing(c)) + ' trailing',
                    json.dumps(listing(c)).replace('"handle": 1', '"handle": 1,"handle": 1', 1),
                    listing(c), b'{}'):
            self.reject(lambda: self.guard.parse_owned_table(raw, c))

    def test_exact_object_count_no_other_objects_duplicate_or_missing(self):
        c = self.contract()
        for kind in ('table', 'chain', 'rule', 'set', 'map', 'flowtable', 'counter', 'metainfo'):
            raw = listing(c)
            raw['nftables'].append({kind: copy.deepcopy(raw['nftables'][1]['table'])})
            self.reject(lambda: self.parse(raw))
        for index in (1, 2, 3):
            raw = listing(c)
            del raw['nftables'][index]
            self.reject(lambda: self.parse(raw))

    def test_table_chain_rule_schema_semantics_comments_handles_and_flags(self):
        c = self.contract()
        for index, kind in ((1, 'table'), (2, 'chain'), (3, 'rule')):
            base = listing(c)['nftables'][index][kind]
            for key in base:
                raw = listing(c)
                del raw['nftables'][index][kind][key]
                self.reject(lambda: self.parse(raw))
            for key, value in [('family', 'ip'), ('comment', 'owned'), ('handle', True),
                               ('handle', 0), ('handle', 1.0), ('handle', -1),
                               ('flags', []), ('unknown', None)]:
                raw = listing(c)
                raw['nftables'][index][kind][key] = value
                self.reject(lambda: self.parse(raw))
        for key, value in [('name', 'input'), ('type', 'route'), ('hook', 'input'),
                           ('prio', -9), ('prio', '-10'), ('policy', 'drop'), ('table', 'foreign')]:
            raw = listing(c)
            raw['nftables'][2]['chain'][key] = value
            self.reject(lambda: self.parse(raw))

    def test_expressions_reject_exceptions_different_uid_tokens_and_bool(self):
        c = self.contract()
        baseline = listing(c)['nftables'][3]['rule']['expr']
        mutations = [[{'accept': None}] + baseline, baseline + [{'accept': None}],
                     baseline[::-1], baseline[:2], baseline * 2,
                     [{'match': {'left': {'meta': {'key': 'oifname'}}, 'op': '==', 'right': 'lo'}}] + baseline,
                     [{'match': {'left': {'ct': {'key': 'state'}}, 'op': 'in', 'right': ['established']}}] + baseline,
                     [{'match': {'left': {'payload': {'field': 'dport', 'protocol': 'udp'}},
                                 'op': '==', 'right': 53}}] + baseline]
        for field, value in [('op', '!='), ('right', 1000), ('right', True), ('right', 999.0),
                             ('left', {'meta': {'key': 'skgid'}}), ('unknown', 1)]:
            expr = copy.deepcopy(baseline)
            expr[0]['match'][field] = value
            mutations.append(expr)
        for field in ('packets', 'bytes'):
            for value in (True, -1, 0.0, '0', None):
                expr = copy.deepcopy(baseline)
                expr[1]['counter'][field] = value
                mutations.append(expr)
        mutations.extend([[baseline[0], {'counter': {}}, baseline[2]],
                          [baseline[0], baseline[1], {'drop': False}]])
        for expr in mutations:
            raw = listing(c)
            raw['nftables'][3]['rule']['expr'] = expr
            self.reject(lambda: self.parse(raw))

    def test_metainfo_is_optional_strict_and_never_ownership(self):
        c = self.contract()
        for key, value in [('version', '1.1.4'), ('json_schema_version', True),
                           ('json_schema_version', 2), ('release_name', ''), ('unknown', 0)]:
            raw = listing(c)
            raw['nftables'][0]['metainfo'][key] = value
            self.reject(lambda: self.parse(raw))
        self.reject(lambda: self.parse({'nftables': [listing(c)['nftables'][0]]}))

    def test_tampered_contract_cannot_relax_parser(self):
        c = self.contract()
        for key, value in [('semantics', {}), ('comments', {}), ('schema', 'foreign'),
                           ('general_atomicity', True)]:
            changed = copy.deepcopy(c)
            changed[key] = value
            self.reject(lambda: self.parse(listing(c), changed))



# Task2: injected native operations only. No real adapter is instantiated here.
class FakeNative:
    def __init__(self, guard, binding, observation):
        self.guard = guard
        self.binding = copy.deepcopy(binding)
        self.observation = copy.deepcopy(observation)
        self.calls = []
        self.snapshots = []
        self.check_result = dict(known=True, rc=0, stdout='', stderr='')
        self.create_result = copy.deepcopy(self.check_result)
        self.delete_result = copy.deepcopy(self.check_result)
        self.raw = json.dumps(listing(guard.build_contract(binding, observation, now=NOW)))
        self.time = NOW
        self.present = False
        self.error_on = None

    def now(self):
        return self.time

    def describe(self):
        return dict(kind='FAKE_NATIVE_SYNTHETIC_ONLY', source_sha256='a' * 64, tools={})

    def collect(self, binding):
        self.calls.append('collect')
        if self.error_on == 'collect':
            raise self.guard.GuardRefusal('NATIVE')
        if self.snapshots:
            return copy.deepcopy(self.snapshots.pop(0))
        o = copy.deepcopy(self.observation)
        if self.present:
            o['table_list']['tables'] = [dict(family='inet', name=self.guard.TABLE)]
        return o

    def syntax_check(self, batch):
        self.calls.append(('check', batch))
        return self.check_result

    def create(self, batch):
        self.calls.append(('create', batch))
        self.present = True
        if self.error_on == 'create':
            raise TimeoutError()
        return self.create_result

    def read_owned(self, contract=None):
        # Protocol extension: current gate binding and historical ownership differ.
        self.owned_contracts = getattr(self, 'owned_contracts', []) + [copy.deepcopy(contract)]
        self.calls.append('read_owned')
        if self.error_on == 'read_owned':
            raise TimeoutError()
        return self.raw

    def delete_handle(self, handle):
        self.calls.append(('delete', handle))
        self.present = False
        if self.error_on == 'delete':
            raise TimeoutError()
        return self.delete_result


class GuardMachineTests(unittest.TestCase):
    setUp = GuardContractTests.setUp

    def fake(self):
        return FakeNative(self.guard, self.binding, self.observation)

    def run_guard(self, fake=None, **kwargs):
        self.assertTrue(hasattr(self.guard, 'run_guard'), 'Task2 state machine is missing')
        return self.guard.run_guard(self.binding, fake or self.fake(), **kwargs)

    def status(self, result):
        self.assertEqual(set(result), {'source', 'observed_at', 'code_sha', 'scope',
                                      'evidence', 'expiry', 'outcome'})
        return result['outcome']['status']

    def created_receipt(self):
        f = self.fake()
        receipt = self.run_guard(f, mode='apply')
        self.assertEqual(self.status(receipt),
                         'HOST_UID_INET_OUTPUT_GUARD_CONFIGURED_TRAFFIC_NOT_VERIFIED')
        raw = json.dumps(receipt, sort_keys=True).encode()
        import hashlib
        return f, raw, hashlib.sha256(raw).hexdigest()

    def test_default_only_collects_without_check_or_write(self):
        f = self.fake()
        self.assertEqual(self.status(self.run_guard(f)), 'CHECK_ONLY_READY_NO_MUTATION')
        self.assertEqual(f.calls, ['collect'])

    def test_invalid_mode_and_bad_binding_do_not_collect(self):
        f = self.fake()
        self.assertEqual(self.status(self.run_guard(f, mode='replace')), 'REFUSED')
        self.assertEqual(f.calls, [])
        self.binding['expected_uid'] = True
        self.assertEqual(self.status(self.run_guard(f, mode='apply')), 'REFUSED')
        self.assertEqual(f.calls, [])

    def test_failed_preflight_and_check_never_create(self):
        for error in ('identity', 'check', 'unknown_check', 'collect'):
            f = self.fake()
            if error == 'identity':
                f.observation['euid'] = 1
            elif error == 'check':
                f.check_result['rc'] = 1
            elif error == 'unknown_check':
                f.check_result['known'] = False
            else:
                f.error_on = 'collect'
            self.assertEqual(self.status(self.run_guard(f, mode='apply')), 'REFUSED')
            self.assertFalse(any(type(x) is tuple and x[0] == 'create' for x in f.calls))

    def test_apply_exact_order_and_exclusive_cli_batch(self):
        f, raw, sha = self.created_receipt()
        kinds = [x[0] if type(x) is tuple else x for x in f.calls]
        self.assertEqual(kinds, ['collect', 'check', 'collect', 'create', 'read_owned'])
        batch = f.calls[1][1]
        self.assertEqual(batch, f.calls[3][1])
        self.assertTrue(batch.startswith('create table inet omo_public_egress_v1 '))
        self.assertIn('type filter hook output priority -10; policy accept;', batch)
        self.assertIn('meta skuid 999 counter drop comment', batch)
        self.assertNotIn('replace', batch)
        self.assertNotIn('flush', batch)
        self.assertEqual(batch.count('\n'), 3)
        import hashlib
        receipt = json.loads(raw)
        self.assertEqual(receipt['evidence']['batch_sha256'], hashlib.sha256(batch.encode()).hexdigest())
        self.assertEqual(receipt['evidence']['create_exit'], 0)

    def test_every_fresh_binding_and_process_or_table_drift_prevents_create(self):
        for key in ('boot_id_sha256', 'source_sha256', 'machine_id_sha256', 'target', 'uid',
                    'gid', 'process', 'table'):
            f = self.fake()
            drift = copy.deepcopy(self.observation)
            if key in drift:
                drift[key] = 'd' * 64 if key.endswith('sha256') else 'bot02'
            elif key in ('uid', 'gid'):
                drift['accounts'][0][key] += 1
            elif key == 'process':
                drift['thread_scan']['counts']['filesystem'] = 1
            else:
                drift['table_list']['tables'] = [dict(family='ip6', name=self.guard.TABLE)]
            f.snapshots = [self.observation, drift]
            self.assertEqual(self.status(self.run_guard(f, mode='apply')), 'REFUSED')
            self.assertFalse(any(type(x) is tuple and x[0] == 'create' for x in f.calls))

    def test_create_failure_timeout_lost_output_never_retry_delete_or_claim_success(self):
        for failure in ('nonzero', 'unknown', 'lost', 'timeout', 'read_timeout', 'bad_table'):
            f = self.fake()
            if failure == 'nonzero':
                f.create_result['rc'] = 1
            elif failure == 'unknown':
                f.create_result['known'] = False
            elif failure == 'lost':
                f.create_result['stdout'] = None
            elif failure == 'timeout':
                f.error_on = 'create'
            elif failure == 'read_timeout':
                f.error_on = 'read_owned'
            else:
                foreign = json.loads(f.raw)
                foreign['nftables'][3]['rule']['expr'].append({'accept': None})
                f.raw = json.dumps(foreign)
            self.assertEqual(self.status(self.run_guard(f, mode='apply')),
                             'EFFECT_UNKNOWN_OR_POSTVERIFY_FAILED')
            self.assertEqual(sum(type(x) is tuple and x[0] == 'create' for x in f.calls), 1)
            self.assertFalse(any(type(x) is tuple and x[0] == 'delete' for x in f.calls))
            self.assertLessEqual(f.calls.count('read_owned'), 1)

    def test_saved_contract_does_not_refresh_expired_binding(self):
        f = self.fake()
        f.time = '2026-10-21T00:10:01Z'
        self.assertEqual(self.status(self.run_guard(f, mode='apply')), 'REFUSED')
        self.assertFalse(any(type(x) is tuple for x in f.calls))

    def test_rollback_explicit_exact_receipt_sha_and_success_only(self):
        f, raw, sha = self.created_receipt()
        for mode, receipt, digest in [('check-only', raw, sha), ('rollback', raw, '0' * 64),
                                     ('rollback', raw + b' ', sha), ('rollback', None, sha)]:
            other = self.fake()
            self.assertEqual(self.status(self.run_guard(other, mode=mode,
                             creation_receipt=receipt, creation_receipt_sha256=digest)), 'REFUSED')
            self.assertEqual(other.calls, [])
        for field in ('target', 'boot_id_sha256', 'source_sha256', 'operation_id',
                      'expected_uid', 'expected_gid'):
            tamper = json.loads(raw)
            value = tamper['evidence']['contract']['binding'][field]
            tamper['evidence']['contract']['binding'][field] = value + 1 if type(value) is int else 'd' * len(value)
            altered = json.dumps(tamper).encode()
            import hashlib
            other = self.fake()
            self.assertEqual(self.status(self.run_guard(other, mode='rollback',
                             creation_receipt=altered,
                             creation_receipt_sha256=hashlib.sha256(altered).hexdigest())), 'REFUSED')
            self.assertEqual(other.calls, [])
        tamper = json.loads(raw)
        tamper['outcome']['status'] = 'EFFECT_UNKNOWN_OR_POSTVERIFY_FAILED'
        altered = json.dumps(tamper).encode()
        import hashlib
        self.assertEqual(self.status(self.run_guard(mode='rollback', creation_receipt=altered,
                         creation_receipt_sha256=hashlib.sha256(altered).hexdigest())), 'REFUSED')

    def test_rollback_absent_is_not_success_and_old_receipt_refused(self):
        f, raw, sha = self.created_receipt()
        f.present = False
        f.calls = []
        self.assertEqual(self.status(self.run_guard(f, mode='rollback', creation_receipt=raw,
                         creation_receipt_sha256=sha)), 'ALREADY_ABSENT_NOT_PROVEN_ROLLBACK')
        self.assertEqual(f.calls, ['collect'])
        f.time = '2026-10-21T00:10:01Z'
        f.calls = []
        self.assertEqual(self.status(self.run_guard(f, mode='rollback', creation_receipt=raw,
                         creation_receipt_sha256=sha)), 'REFUSED')
        self.assertNotIn('read_owned', f.calls)

    def test_rollback_last_fresh_handle_and_absent_confirmation(self):
        f, raw, sha = self.created_receipt()
        obj = json.loads(f.raw)
        obj['nftables'][1]['table']['handle'] = 41
        f.raw = json.dumps(obj)
        f.calls = []
        result = self.run_guard(f, mode='rollback', creation_receipt=raw, creation_receipt_sha256=sha)
        self.assertEqual(self.status(result), 'HOST_UID_INET_OUTPUT_GUARD_REMOVED_TRAFFIC_NOT_VERIFIED')
        self.assertEqual(f.calls, ['collect', 'read_owned', 'collect', 'read_owned', ('delete', 41), 'collect'])

    def test_rollback_extra_rule_bad_token_missing_handle_or_wrong_host_never_delete(self):
        for failure in ('extra', 'token', 'handle', 'host', 'process', 'other_family'):
            f, raw, sha = self.created_receipt()
            obj = json.loads(f.raw)
            if failure == 'extra':
                obj['nftables'].append(copy.deepcopy(obj['nftables'][-1]))
            elif failure == 'token':
                obj['nftables'][1]['table']['comment'] = 'foreign'
            elif failure == 'handle':
                del obj['nftables'][1]['table']['handle']
            elif failure == 'host':
                f.observation['machine_id_sha256'] = 'd' * 64
            elif failure == 'process':
                f.observation['thread_scan']['counts']['real'] = 1
            else:
                drift = copy.deepcopy(f.observation)
                drift['table_list']['tables'] = [dict(family='ip', name=self.guard.TABLE)]
                f.snapshots = [drift]
            f.raw = json.dumps(obj)
            f.calls = []
            self.assertEqual(self.status(self.run_guard(f, mode='rollback', creation_receipt=raw,
                             creation_receipt_sha256=sha)), 'REFUSED')
            self.assertFalse(any(type(x) is tuple and x[0] == 'delete' for x in f.calls))

    def test_rollback_delete_unknown_stops_without_retry_or_create(self):
        for failure in ('nonzero', 'unknown', 'timeout'):
            f, raw, sha = self.created_receipt()
            if failure == 'nonzero':
                f.delete_result['rc'] = 1
            elif failure == 'unknown':
                f.delete_result['known'] = False
            else:
                f.error_on = 'delete'
            f.calls = []
            self.assertEqual(self.status(self.run_guard(f, mode='rollback', creation_receipt=raw,
                             creation_receipt_sha256=sha)), 'EFFECT_UNKNOWN_OR_POSTVERIFY_FAILED')
            self.assertEqual(sum(type(x) is tuple and x[0] == 'delete' for x in f.calls), 1)
            self.assertFalse(any(type(x) is tuple and x[0] == 'create' for x in f.calls))
            self.assertEqual(f.calls[-1], ('delete', 1))


    def test_creation_receipt_requires_original_provenance_and_complete_postverify(self):
        import hashlib
        f, raw, sha = self.created_receipt()
        for field in ('kind', 'basis', 'postverify', 'postverify_sha256', 'batch_sha256', 'scope'):
            receipt = json.loads(raw)
            if field == 'kind':
                receipt['source']['kind'] = 'NO_NATIVE_EXECUTION'
            elif field == 'basis':
                receipt['source']['native_basis']['bot02']['bot02_independent_review_sha256'] = '0' * 64
            elif field == 'postverify':
                receipt['evidence']['postverify']['rule_handle'] = True
            elif field in ('postverify_sha256', 'batch_sha256'):
                del receipt['evidence'][field]
            else:
                receipt['scope']['unit_zone'] = 'ADMITTED'
            modified = json.dumps(receipt).encode()
            other = self.fake()
            other.present = True
            result = self.run_guard(other, mode='rollback', creation_receipt=modified,
                                   creation_receipt_sha256=hashlib.sha256(modified).hexdigest())
            self.assertEqual(self.status(result), 'REFUSED', field)
            self.assertEqual(other.calls, [], field)

    def test_native_pre_send_refusal_stays_refused(self):
        self.assertTrue(hasattr(self.guard, 'MutationNotSent'), 'typed pre-send refusal is missing')
        f = self.fake()
        def refused(batch):
            f.calls.append('native_gate_refused')
            raise self.guard.MutationNotSent('SOURCE')
        f.create = refused
        self.assertEqual(self.status(self.run_guard(f, mode='apply')), 'REFUSED')
        self.assertNotIn('read_owned', f.calls)


class NativeBoundaryTests(unittest.TestCase):
    setUp = GuardContractTests.setUp

    def test_cli_defaults_target_modes_and_receipt_pairing(self):
        self.assertTrue(hasattr(self.guard, 'parse_cli'), 'Task2 CLI boundary is missing')
        base = ['--target', 'bot01', '--binding', '/controlled/binding.json',
                '--binding-sha256', 'a' * 64]
        args = self.guard.parse_cli(base)
        self.assertEqual(args.mode, 'check-only')
        for extra in (['--apply', '--rollback'], ['--unknown'], ['--target', 'bot03'],
                      ['--rollback'], ['--creation-receipt', '/controlled/receipt.json']):
            with self.assertRaises(self.guard.GuardRefusal):
                self.guard.parse_cli(base + extra)
        self.assertEqual(self.guard.parse_cli(base + ['--apply']).mode, 'apply')
        args = self.guard.parse_cli(base + ['--rollback', '--creation-receipt', '/controlled/r.json',
                                          '--creation-receipt-sha256', 'b' * 64])
        self.assertEqual(args.mode, 'rollback')

    def test_controlled_file_metadata_root_regular_no_write_and_exact_bytes(self):
        self.assertTrue(hasattr(self.guard, 'read_controlled'), 'Task2 safe file boundary is missing')
        import hashlib
        import os
        import stat
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import patch
        real_fstat = os.fstat
        def trusted_fstat(fd):
            st = real_fstat(fd)
            return SimpleNamespace(st_uid=0, st_mode=st.st_mode, st_dev=st.st_dev,
                                   st_ino=st.st_ino, st_size=st.st_size, st_mtime_ns=st.st_mtime_ns)
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / 'binding.json'
            file.write_bytes(b'{"exact":true}\n')
            file.chmod(0o600)
            digest = hashlib.sha256(file.read_bytes()).hexdigest()
            # Descriptor-relative ancestor enforcement is independently tested below.
            with patch.object(self.guard, '_open_parent', return_value=os.open(tmp, os.O_RDONLY)), \
                 patch.object(self.guard.os, 'fstat', side_effect=trusted_fstat):
                self.assertEqual(self.guard.read_controlled(str(file), digest), file.read_bytes())
            with patch.object(self.guard, '_open_parent', return_value=os.open(tmp, os.O_RDONLY)), \
                 patch.object(self.guard.os, 'fstat', side_effect=trusted_fstat):
                with self.assertRaises(self.guard.GuardRefusal):
                    self.guard.read_controlled(str(file), 'f' * 64)
            file.chmod(0o620)
            with patch.object(self.guard, '_open_parent', return_value=os.open(tmp, os.O_RDONLY)), \
                 patch.object(self.guard.os, 'fstat', side_effect=trusted_fstat):
                with self.assertRaises(self.guard.GuardRefusal):
                    self.guard.read_controlled(str(file), digest)
            link = Path(tmp) / 'link'
            link.symlink_to(file)
            with patch.object(self.guard, '_open_parent', return_value=os.open(tmp, os.O_RDONLY)):
                with self.assertRaises(self.guard.GuardRefusal):
                    self.guard.read_controlled(str(link), digest)
        for mode, uid in ((stat.S_IFREG | 0o600, 1), (stat.S_IFDIR | 0o700, 0),
                          (stat.S_IFREG | 0o602, 0), (stat.S_IFREG | 0o660, 0)):
            with self.assertRaises(self.guard.GuardRefusal):
                self.guard._trusted_stat(SimpleNamespace(st_uid=uid, st_mode=mode), directory=False)
        for path in ('relative', '/a/../b', '/a//b', '<stdin>'):
            with self.assertRaises(self.guard.GuardRefusal):
                self.guard.read_controlled(path, 'a' * 64)

    def test_account_parser_uses_actual_id_group_set_and_separate_primary(self):
        self.assertTrue(hasattr(self.guard, 'parse_account'), 'Task2 exact account parser is missing')
        p = 'omo-public:x:989:989::/var/lib/omo-public:/usr/sbin/nologin\n'
        g = 'omo-public:x:989:\n'
        state = 'omo-public L 2026-10-20 0 99999 7 -1\n'
        account = self.guard.parse_account(p, p, g, g, '989\n', state)
        self.assertEqual(account['groups'], [dict(name='omo-public', gid=989)])
        self.assertEqual(account['uid'], 989)
        for gids in ('', '989 27\n', '989 989\n', '0\n', 'True\n'):
            with self.assertRaises(self.guard.GuardRefusal):
                self.guard.parse_account(p, p, g, g, gids, state)
        for field in ('passwd', 'uid_lookup', 'group', 'gid_lookup', 'locked'):
            values = [p, p, g, g, '989\n', state]
            index = {'passwd': 0, 'uid_lookup': 1, 'group': 2, 'gid_lookup': 3, 'locked': 5}[field]
            values[index] = values[index] + values[index] if index != 5 else 'omo-public P 2026-10-20 0 99999 7 -1\n'
            with self.assertRaises(self.guard.GuardRefusal):
                self.guard.parse_account(*values)

    def test_table_inventory_only_metadata_not_other_rules_or_comments(self):
        self.assertTrue(hasattr(self.guard, 'parse_inventory'), 'Task2 metadata parser is missing')
        raw = json.dumps({'nftables': [listing(self.guard.build_contract(
            self.binding, self.observation, now=NOW))['nftables'][0],
            {'table': {'family': 'ip', 'name': 'unrelated', 'handle': 9, 'comment': 'never-export'}}]})
        self.assertEqual(self.guard.parse_inventory(raw)['tables'], [dict(family='ip', name='unrelated')])
        for bad in ('{"nftables":[],"nftables":[]}', '{"nftables":[{"rule":{}}]}',
                    '{"nftables":[{"table":{"family":"ip","name":"x","unknown":true}}]}'):
            with self.assertRaises(self.guard.GuardRefusal):
                self.guard.parse_inventory(bad)

    def test_cli_emits_seven_fields_and_refuses_untrusted_source_without_native_commands(self):
        self.assertTrue(hasattr(self.guard, 'main'), 'Task2 CLI entry is missing')
        import contextlib
        import io
        from unittest.mock import patch
        out = io.StringIO()
        with patch.object(self.guard, 'LinuxNative') as native, contextlib.redirect_stdout(out):
            rc = self.guard.main(['--target', 'bot03'])
        self.assertNotEqual(rc, 0)
        self.assertEqual(set(json.loads(out.getvalue())), {'source', 'observed_at', 'code_sha',
                         'scope', 'evidence', 'expiry', 'outcome'})
        native.assert_not_called()


    def test_controlled_leaf_open_is_nonblocking_before_regular_file_check(self):
        import os
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'regular'
            path.write_bytes(b'x')
            path.chmod(0o600)
            parent = os.open(tmp, os.O_RDONLY)
            real_open = os.open
            flags_seen = []
            def observe_open(name, flags, **kwargs):
                flags_seen.append(flags)
                return real_open(name, flags, **kwargs)
            with patch.object(self.guard, '_open_parent', return_value=parent), \
                 patch.object(self.guard.os, 'open', side_effect=observe_open), \
                 patch.object(self.guard, '_trusted_stat'):
                self.guard.read_controlled(str(path))
            self.assertEqual(len(flags_seen), 1)
            self.assertTrue(flags_seen[0] & os.O_NONBLOCK, 'FIFO must never block before fstat rejects it')


    def test_source_binding_and_platform_gate_only_fixed_synthetic_reads(self):
        import hashlib
        from types import SimpleNamespace
        from unittest.mock import patch
        machine = b'0123456789abcdef0123456789abcdef'
        boot = b'01234567-0123-0123-0123-0123456789ab'
        source = b'controlled synthetic Python source'
        binding = copy.deepcopy(self.binding)
        # Keep fixed target machine pin enforced; this synthetic hash is not a host pin.
        machine_hash = hashlib.sha256(machine).hexdigest()
        binding['machine_id_sha256'] = machine_hash
        binding['boot_id_sha256'] = hashlib.sha256(boot).hexdigest()
        binding['source_sha256'] = hashlib.sha256(source).hexdigest()
        raw = json.dumps(binding).encode()
        bdigest = hashlib.sha256(raw).hexdigest()
        source_path = str(ROOT / 'ops/unit/egress_guard.py')
        files = {'/controlled/binding.json': raw, source_path: source,
                 '/etc/machine-id': machine + b'\n',
                 '/usr/share/man/man8/nft.8.gz': b'man8',
                 '/usr/share/man/man5/libnftables-json.5.gz': b'man5'}
        def read(path, digest=None):
            value = files[path]
            if path in ('/controlled/binding.json', source_path) and digest != hashlib.sha256(value).hexdigest():
                raise self.guard.GuardRefusal('FILE')
            return value
        inode = SimpleNamespace(st_dev=4, st_ino=40)
        with patch.object(self.guard.sys, 'platform', 'linux'), \
             patch.object(self.guard.os, 'geteuid', return_value=0), \
             patch.object(self.guard, 'MACHINE_PINS', {'bot01': machine_hash, 'bot02': MACHINES['bot02']}), \
             patch.object(self.guard, 'read_controlled', side_effect=read) as reader, \
             patch.object(self.guard.os, 'stat', return_value=inode), \
             patch.object(self.guard.LinuxNative, '_fixed_bytes', return_value=boot + b'\n'), \
             patch.object(self.guard.LinuxNative, '_text', return_value='nftables v1.1.3 (Commodore Bullmoose #4)\n'), \
             patch.object(self.guard.LinuxNative, 'now', return_value=NOW), \
             patch.object(self.guard.subprocess, 'Popen') as process:
            native = self.guard.LinuxNative(binding, binding_path='/controlled/binding.json', binding_sha256=bdigest)
            native._gate()
            self.assertEqual(native.source_sha256, binding['source_sha256'])
            source_reads = [c for c in reader.call_args_list if c.args[0] == source_path]
            self.assertEqual(source_reads[0].args[1], binding['source_sha256'])
            files[source_path] = b'different bytes'
            with self.assertRaises(self.guard.GuardRefusal):
                native._gate()
            files[source_path] = source
            with patch.object(self.guard, '__file__', '<stdin>'):
                with self.assertRaises(self.guard.GuardRefusal):
                    native._gate()
            with patch.object(self.guard.os, 'geteuid', return_value=1000):
                with self.assertRaises(self.guard.GuardRefusal):
                    native._gate()
            with patch.object(self.guard.sys, 'platform', 'darwin'):
                with self.assertRaises(self.guard.GuardRefusal):
                    native._gate()
            with patch.object(self.guard.os, 'stat', side_effect=[inode, SimpleNamespace(st_dev=4, st_ino=41)]):
                with self.assertRaises(self.guard.GuardRefusal):
                    native._gate()
            process.assert_not_called()

    def test_proc_full_thread_four_uid_scan_malformed_denied_and_transient(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        class Directory:
            def __init__(self, names):
                self.names = names
            def __enter__(self):
                return [SimpleNamespace(name=name) for name in self.names]
            def __exit__(self, *args):
                return False
        directories = {'/proc': ['1', '7', '22', 'net'], '/proc/1/task': ['1'],
                       '/proc/7/task': ['7', '8'], '/proc/22/task': ['22', '23']}
        data = {'1': b'Uid:\t0\t0\t0\t0\n', '7': b'Uid:\t0\t0\t0\t0\n',
                '8': b'Uid:\t999\t0\t0\t0\n', '22': b'Uid:\t0\t999\t999\t999\n',
                '23': b'Uid:\t0\t0\t0\t0\n'}
        def status(path, maximum):
            return data[path.split('/')[-2]]
        native = object.__new__(self.guard.LinuxNative)
        native.binding = copy.deepcopy(self.binding)
        with patch.object(self.guard.os, 'scandir', side_effect=lambda path: Directory(directories[path])), \
             patch.object(self.guard.os, 'getpid', return_value=7), \
             patch.object(native, '_fixed_bytes', side_effect=status):
            scan = native._scan_threads()
            self.assertEqual(scan['counts'], dict(real=1, effective=1, saved=1, filesystem=1))
            self.assertTrue(scan['complete'])
            data['23'] = b'Uid:\t0\t0\t0\n'
            with self.assertRaises(self.guard.GuardRefusal):
                native._scan_threads()
            data['23'] = b'Uid:\t0\t0\t0\t0\n'
            with patch.object(native, '_fixed_bytes', side_effect=PermissionError()):
                with self.assertRaises(self.guard.GuardRefusal):
                    native._scan_threads()
            def transient(path, maximum):
                if '/23/status' in path:
                    raise FileNotFoundError()
                return status(path, maximum)
            with patch.object(native, '_fixed_bytes', side_effect=transient):
                self.assertTrue(native._scan_threads()['complete'])
            with patch.object(native, '_fixed_bytes', side_effect=FileNotFoundError()):
                with self.assertRaises(self.guard.GuardRefusal):
                    native._scan_threads()

    def test_native_runner_timeout_is_bounded_unknown_and_redacted_without_real_process(self):
        from unittest.mock import Mock, patch
        native = object.__new__(self.guard.LinuxNative)
        native.commands = []
        fake_process = Mock()
        fake_process.pid = 77
        fake_process.poll.return_value = None
        fake_process.wait.return_value = -9
        fake_selector = Mock()
        fake_selector.get_map.return_value = {'stdout': 1, 'stderr': 2}
        with patch.object(native, '_tool', return_value='/usr/sbin/nft'), \
             patch.object(self.guard.subprocess, 'Popen', return_value=fake_process) as popen, \
             patch.object(self.guard.selectors, 'DefaultSelector', return_value=fake_selector), \
             patch.object(self.guard.os, 'set_blocking'), \
             patch.object(self.guard.os, 'killpg') as kill, \
             patch.object(self.guard.time, 'monotonic', side_effect=[0, 11]):
            result = native._run('/usr/sbin/nft', ['-f', '-'], 'fixed batch', mutating=True)
        self.assertFalse(result['known'])
        self.assertIsNone(result['stdout'])
        kill.assert_called_once_with(77, self.guard.signal.SIGKILL)
        self.assertEqual(fake_process.wait.call_args.kwargs, {'timeout': 1})
        self.assertEqual(popen.call_args.args[0], ['/usr/sbin/nft', '-f', '-'])
        kwargs = popen.call_args.kwargs
        self.assertTrue(kwargs['close_fds'])
        self.assertTrue(kwargs['start_new_session'])
        self.assertEqual(kwargs['cwd'], '/')
        self.assertEqual(kwargs['env'], {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin', 'LC_ALL': 'C', 'LANG': 'C'})
        self.assertEqual(native.commands[0]['diagnostic'], 'TIMEOUT')
        self.assertNotIn('stdout', native.commands[0])
        self.assertNotIn('stderr', native.commands[0])

    def test_native_create_once_delete_final_handle_and_pre_gate_no_process(self):
        from unittest.mock import patch
        native = object.__new__(self.guard.LinuxNative)
        native.binding = copy.deepcopy(self.binding)
        native._create_sent = native._delete_sent = False
        native._last_handle = None
        contract = self.guard.build_contract(self.binding, self.observation, now=NOW)
        batch = self.guard.render_batch(contract)
        with patch.object(native, '_gate'), patch.object(native, '_run', return_value={}) as runner:
            native.create(batch)
            self.assertEqual(runner.call_args.args, ('/usr/sbin/nft', ['-f', '-'], batch))
            with self.assertRaises(self.guard.MutationNotSent):
                native.create(batch)
            runner.assert_called_once()
        native._create_sent = False
        with patch.object(native, '_gate', side_effect=self.guard.GuardRefusal('SOURCE')), \
             patch.object(native, '_run') as runner:
            with self.assertRaises(self.guard.MutationNotSent):
                native.create(batch)
            runner.assert_not_called()
        raw = listing(contract)
        raw['nftables'][1]['table']['handle'] = 89
        with patch.object(native, '_gate'), patch.object(native, '_text', return_value=json.dumps(raw)), \
             patch.object(native, '_run', return_value={}) as runner:
            native.read_owned()
            for handle in (True, 1, 0, '89'):
                with self.assertRaises(self.guard.MutationNotSent):
                    native.delete_handle(handle)
            native.delete_handle(89)
            runner.assert_called_once_with('/usr/sbin/nft', ['delete', 'table', 'inet', 'handle', '89'], mutating=True)
            with self.assertRaises(self.guard.MutationNotSent):
                native.delete_handle(89)

    def test_controlled_ancestor_walk_never_follows_links_or_writable_directories(self):
        import os
        import stat
        from types import SimpleNamespace
        from unittest.mock import patch
        trusted = SimpleNamespace(st_uid=0, st_mode=stat.S_IFDIR | 0o755)
        writable = SimpleNamespace(st_uid=0, st_mode=stat.S_IFDIR | 0o775)
        with patch.object(self.guard.os, 'open', side_effect=[10, 11, 12]) as opened, \
             patch.object(self.guard.os, 'fstat', return_value=trusted), \
             patch.object(self.guard.os, 'close') as closed:
            self.assertEqual(self.guard._open_parent('/controlled/ops/binding.json'), 12)
            self.assertEqual(opened.call_args_list[1].kwargs, {'dir_fd': 10})
            self.assertEqual(opened.call_args_list[2].kwargs, {'dir_fd': 11})
            for call in opened.call_args_list:
                self.assertTrue(call.args[1] & os.O_NOFOLLOW)
                self.assertTrue(call.args[1] & os.O_DIRECTORY)
            self.assertEqual([c.args[0] for c in closed.call_args_list], [10, 11])
        with patch.object(self.guard.os, 'open', side_effect=[10, 11]), \
             patch.object(self.guard.os, 'fstat', side_effect=[trusted, writable]), \
             patch.object(self.guard.os, 'close') as closed:
            with self.assertRaises(self.guard.GuardRefusal):
                self.guard._open_parent('/controlled/ops/binding.json')
            self.assertEqual([c.args[0] for c in closed.call_args_list], [10, 11])

    def test_cli_default_synthetic_binding_fixture_never_constructs_native_process(self):
        import contextlib
        import io
        from unittest.mock import patch
        fake = FakeNative(self.guard, self.binding, self.observation)
        argv = ['--target', 'bot01', '--binding', '/controlled/binding.json', '--binding-sha256', 'a' * 64]
        out = io.StringIO()
        with patch.object(self.guard.sys, 'platform', 'linux'), \
             patch.object(self.guard.os, 'geteuid', return_value=0), \
             patch.object(self.guard, 'read_controlled', return_value=json.dumps(self.binding).encode()), \
             patch.object(self.guard, 'LinuxNative', return_value=fake), \
             patch.object(self.guard.subprocess, 'Popen') as process, contextlib.redirect_stdout(out):
            self.assertEqual(self.guard.main(argv), 0)
        self.assertEqual(json.loads(out.getvalue())['outcome']['status'], 'CHECK_ONLY_READY_NO_MUTATION')
        self.assertEqual(fake.calls, ['collect'])
        process.assert_not_called()


    def test_failed_native_preflight_keeps_actual_command_and_source_evidence(self):
        import contextlib
        import io
        from unittest.mock import patch
        argv = ['--target', 'bot01', '--binding', '/controlled/binding.json', '--binding-sha256', 'a' * 64]
        def failed_gate(native):
            native.source_sha256 = 'a' * 64
            native.commands.append(dict(argv=['/usr/sbin/nft', '--version'], exit=1,
                                        diagnostic='NONEMPTY_UNCLASSIFIED'))
            raise self.guard.GuardRefusal('BASIS')
        out = io.StringIO()
        with patch.object(self.guard.sys, 'platform', 'linux'), \
             patch.object(self.guard.os, 'geteuid', return_value=0), \
             patch.object(self.guard, 'read_controlled', return_value=json.dumps(self.binding).encode()), \
             patch.object(self.guard.LinuxNative, 'now', return_value=NOW), \
             patch.object(self.guard.LinuxNative, '_gate', new=failed_gate), \
             patch.object(self.guard.subprocess, 'Popen') as process, contextlib.redirect_stdout(out):
            self.assertEqual(self.guard.main(argv), 2)
        receipt = json.loads(out.getvalue())
        self.assertEqual(receipt['outcome']['status'], 'REFUSED')
        self.assertEqual(receipt['code_sha']['source_sha256'], 'a' * 64)
        self.assertEqual(receipt['evidence']['commands'][0]['argv'], ['/usr/sbin/nft', '--version'])
        process.assert_not_called()


class GuardFixTests(unittest.TestCase):
    """F1/F2 regression cases: synthetic state machine and fully mocked Native only."""
    setUp = GuardContractTests.setUp
    fake = GuardMachineTests.fake
    run_guard = GuardMachineTests.run_guard
    status = GuardMachineTests.status
    created_receipt = GuardMachineTests.created_receipt

    def later_rollback(self):
        f, raw, sha = self.created_receipt()
        self.binding['operation_id'] = 'd' * 32
        self.binding['validated_at'] = '2026-10-21T00:20:00Z'
        f.binding = copy.deepcopy(self.binding)
        f.time = self.binding['validated_at']
        f.observation['observed_at'] = f.time
        f.calls = []
        return f, raw, sha

    def rollback(self, f, raw, sha):
        return self.run_guard(f, mode='rollback', creation_receipt=raw,
                              creation_receipt_sha256=sha)

    def test_f1_new_operation_rolls_back_immutable_old_creation_proof(self):
        import hashlib
        f, raw, sha = self.later_rollback()
        original = bytes(raw)
        old = json.loads(raw)['evidence']['contract']
        result = self.rollback(f, raw, sha)
        self.assertEqual(self.status(result), self.guard.REMOVED)
        self.assertEqual(raw, original)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), sha)
        proof = result['evidence']['creation_proof']
        self.assertEqual(proof['contract'], old)
        self.assertEqual(proof['observed_at'], NOW)
        self.assertEqual(proof['receipt_sha256'], sha)
        self.assertEqual(result['evidence']['authorization'], self.binding)
        self.assertNotEqual(proof['contract']['binding']['validated_at'], self.binding['validated_at'])
        self.assertEqual(f.owned_contracts[-2:], [old, old])
        self.assertEqual(result['scope']['unit_zone'], 'NOT_GRANTED')
        self.assertEqual(result['source']['kind'], 'FAKE_NATIVE_SYNTHETIC_ONLY')

    def test_f1_old_replay_and_same_operation_timestamp_refresh_refuse(self):
        for refresh in (False, True):
            f, raw, sha = self.created_receipt()
            f.time = '2026-10-21T00:20:00Z'
            f.observation['observed_at'] = f.time
            if refresh:
                self.binding['validated_at'] = f.time
            f.calls = []
            self.assertEqual(self.status(self.rollback(f, raw, sha)), 'REFUSED')
            self.assertEqual(f.calls, [])
            self.binding, self.observation = fixtures()

    def test_f1_new_authorization_identity_and_history_tampering_refuse(self):
        import hashlib
        for kind in ('target', 'machine_id_sha256', 'boot_id_sha256', 'source_sha256',
                     'expected_uid', 'expected_gid', 'basis', 'receipt_sha', 'token',
                     'extra', 'future', 'causality', 'history_binding_extra'):
            with self.subTest(kind=kind):
                self.binding, self.observation = fixtures()
                f, raw, sha = self.later_rollback()
                if kind in self.binding:
                    if kind == 'target':
                        self.binding[kind] = 'bot02'
                        self.binding['machine_id_sha256'] = MACHINES['bot02']
                    elif kind == 'basis':
                        self.binding[kind]['nft_version'] = 'untrusted-secret'
                    else:
                        self.binding[kind] = 1001 if kind.startswith('expected_') else 'e' * 64
                elif kind == 'receipt_sha':
                    sha = '0' * 64
                elif kind in ('token', 'extra'):
                    obj = json.loads(f.raw)
                    if kind == 'token':
                        obj['nftables'][1]['table']['comment'] = 'untrusted-secret'
                    else:
                        obj['nftables'].append({'set': {'secret': 'untrusted-secret'}})
                    f.raw = json.dumps(obj)
                else:
                    receipt = json.loads(raw)
                    if kind == 'future':
                        receipt['observed_at'] = '2026-10-21T00:21:00Z'
                    elif kind == 'causality':
                        receipt['observed_at'] = '2026-10-21T00:04:59Z'
                    else:
                        receipt['evidence']['contract']['binding']['secret'] = 'untrusted-secret'
                    raw = json.dumps(receipt).encode()
                    sha = hashlib.sha256(raw).hexdigest()
                result = self.rollback(f, raw, sha)
                self.assertEqual(self.status(result), 'REFUSED')
                self.assertFalse(any(type(c) is tuple and c[0] == 'delete' for c in f.calls))
                self.assertNotIn('untrusted-secret', json.dumps(result))

    def test_f1_second_owned_handle_is_used_with_historical_contract(self):
        f, raw, sha = self.later_rollback()
        old = json.loads(raw)['evidence']['contract']
        reads = []
        def read(contract):
            reads.append(copy.deepcopy(contract))
            obj = json.loads(f.raw)
            obj['nftables'][1]['table']['handle'] = 71 if len(reads) == 1 else 83
            return json.dumps(obj)
        f.read_owned = read
        result = self.rollback(f, raw, sha)
        self.assertEqual(self.status(result), self.guard.REMOVED)
        self.assertEqual(reads, [old, old])
        self.assertIn(('delete', 83), f.calls)
        self.assertNotIn(('delete', 1), f.calls)
        self.assertEqual(result['evidence']['owned_reads'][-1]['proof']['table_handle'], 83)

    def test_f2_refused_count_is_actual_complete_and_timed(self):
        f = self.fake()
        f.observation['thread_scan']['counts']['filesystem'] = 3
        result = self.run_guard(f)
        self.assertEqual(result['outcome']['reason'], 'THREAD_SCAN')
        self.assertIn('observations', result['evidence'])
        event = result['evidence']['observations'][0]
        self.assertEqual(event['stage'], 'check')
        self.assertEqual(event['status'], 'COLLECTED')
        self.assertEqual(event['observation']['observed_at'], self.observation['observed_at'])
        self.assertEqual(event['observation']['thread_scan']['counts']['filesystem'], 3)
        self.assertIs(event['observation']['thread_scan']['complete'], True)
        self.assertEqual(event['observation']['accounts']['target_accounts'][0]['uid'], 999)
        self.assertEqual(event['started_at'], NOW)
        self.assertEqual(event['finished_at'], NOW)

    def test_f2_apply_two_collects_and_rollback_strict_and_absence_are_retained(self):
        f, raw, sha = self.created_receipt()
        evidence = json.loads(raw)['evidence']
        self.assertIn('observations', evidence)
        self.assertEqual([x['stage'] for x in evidence['observations']], ['check', 'pre_mutation'])
        self.assertEqual(evidence['owned_reads'][0]['status'], 'VERIFIED')
        result = self.rollback(f, raw, sha)
        self.assertEqual(self.status(result), self.guard.REMOVED)
        self.assertEqual([x['stage'] for x in result['evidence']['observations']],
                         ['rollback_fresh_1', 'rollback_fresh_2', 'rollback_absence'])
        self.assertEqual([x['stage'] for x in result['evidence']['owned_reads']],
                         ['rollback_owned_1', 'rollback_owned_final'])
        self.assertFalse(result['evidence']['observations'][-1]['observation']['table_list']['target_present'])

    def test_f2_unknown_and_definitely_not_sent_have_distinct_attempt_evidence(self):
        f = self.fake()
        f.error_on = 'create'
        result = self.run_guard(f, mode='apply')
        self.assertEqual(self.status(result), self.guard.UNKNOWN)
        self.assertIn('mutation', result['evidence'])
        self.assertEqual(result['evidence']['mutation']['transport'], 'POSSIBLY_SENT')
        self.assertIs(result['evidence']['mutation']['call_attempted'], True)
        self.assertEqual(result['outcome']['kernel_submission'], 'UNKNOWN')
        def refuse(_):
            raise self.guard.MutationNotSent('SOURCE')
        f = self.fake()
        f.create = refuse
        result = self.run_guard(f, mode='apply')
        self.assertEqual(self.status(result), 'REFUSED')
        self.assertEqual(result['evidence']['mutation']['transport'], 'NOT_SENT')
        self.assertIs(result['evidence']['mutation']['call_attempted'], True)

    def test_f2_unknown_observation_fields_and_objects_never_escape(self):
        class Secret:
            def __str__(self):
                raise AssertionError('unknown object must never stringify')
            def __deepcopy__(self, memo):
                return self
        for section in ('accounts', 'thread_scan', 'table_list', 'root'):
            f = self.fake()
            o = f.observation
            target = o if section == 'root' else o[section][0] if section == 'accounts' else o[section]
            target['unknown_secret'] = 'DO-NOT-EXPORT-SECRET'
            target['unknown_object'] = Secret()
            if section == 'thread_scan':
                target['errors'] = ['DO-NOT-EXPORT-SECRET', Secret()]
            result = self.run_guard(f)
            self.assertEqual(self.status(result), 'REFUSED')
            self.assertNotIn('DO-NOT-EXPORT-SECRET', json.dumps(result))

    def native(self):
        n = object.__new__(self.guard.LinuxNative)
        n.binding = copy.deepcopy(self.binding)
        n.source_sha256 = 'a' * 64
        n.tools, n.commands = {}, []
        n._create_sent = n._delete_sent = False
        n._last_handle = None
        return n

    def test_f1_native_read_owned_uses_history_while_gate_keeps_new_binding(self):
        from unittest.mock import patch
        f, raw, sha = self.later_rollback()
        old = json.loads(raw)['evidence']['contract']
        n = self.native()
        with patch.object(n, '_gate') as gate, patch.object(n, '_text', return_value=f.raw), \
             patch.object(self.guard.subprocess, 'Popen') as process:
            import inspect
            self.assertIn('contract', inspect.signature(n.read_owned).parameters)
            self.assertEqual(n.read_owned(old), f.raw)
            self.assertEqual(n.binding, self.binding)
            self.assertEqual(n._last_handle, 1)
            gate.assert_called_once_with()
            process.assert_not_called()

    def test_f2_native_partial_scan_preserves_counts_and_safe_failure_stage(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        class Directory:
            def __init__(self, names): self.names = names
            def __enter__(self): return [SimpleNamespace(name=x) for x in self.names]
            def __exit__(self, *args): return False
        directories = {'/proc': ['1', '7', '9'], '/proc/1/task': ['1'],
                       '/proc/7/task': ['7'], '/proc/9/task': ['9']}
        for failure, category in ((PermissionError('DO-NOT-EXPORT-SECRET'), 'PERMISSION'),
                                  (b'Uid: malformed DO-NOT-EXPORT-SECRET', 'MALFORMED_UIDS'),
                                  (FileNotFoundError('DO-NOT-EXPORT-SECRET'), None)):
            n = self.native()
            def read(path, maximum):
                if '/9/task/' in path:
                    if isinstance(failure, Exception): raise failure
                    return failure
                return b'Uid: 0 0 0 999\n'
            with patch.object(n, '_gate'), patch.object(n, '_account', return_value=self.observation['accounts'][0]), \
                 patch.object(n, '_inventory', return_value=self.observation['table_list']), \
                 patch.object(n, 'now', return_value=NOW), \
                 patch.object(self.guard.os, 'geteuid', return_value=0), \
                 patch.object(self.guard.os, 'getpid', return_value=7), \
                 patch.object(self.guard.os, 'scandir', side_effect=lambda p: Directory(directories[p])), \
                 patch.object(n, '_fixed_bytes', side_effect=read), \
                 patch.object(self.guard.subprocess, 'Popen') as process:
                result = self.guard.run_guard(self.binding, n)
            self.assertEqual(self.status(result), 'REFUSED')
            self.assertIn('observations', result['evidence'])
            event = result['evidence']['observations'][0]
            scan = event['observation']['thread_scan']
            self.assertEqual(scan['counts']['filesystem'], 2)
            if category:
                self.assertFalse(scan['complete'])
                self.assertIn(category, scan['errors'])
                self.assertEqual(event['observation']['components']['table_list'], 'NOT_STARTED')
                self.assertEqual(event['failed_stage'], 'thread_scan')
            else:
                self.assertTrue(scan['complete'])
                self.assertEqual(scan['disappeared'], 1)
            self.assertNotIn('DO-NOT-EXPORT-SECRET', json.dumps(result))
            process.assert_not_called()

    def test_f2_all_disappeared_scan_is_distinct_incomplete_evidence(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        class Directory:
            def __enter__(self): return [SimpleNamespace(name='1'), SimpleNamespace(name='7')]
            def __exit__(self, *args): return False
        n = self.native()
        with patch.object(self.guard.os, 'scandir', return_value=Directory()), \
             patch.object(self.guard.os, 'getpid', return_value=7), \
             patch.object(n, '_fixed_bytes', side_effect=FileNotFoundError('SECRET')):
            with self.assertRaises(self.guard.GuardRefusal): n._scan_threads()
        self.assertTrue(hasattr(n, 'scan_progress'))
        self.assertFalse(n.scan_progress['complete'])
        self.assertEqual(n.scan_progress['readable_threads'], 0)
        self.assertGreater(n.scan_progress['disappeared'], 0)
        self.assertIn('MISSING_REQUIRED_THREADS', n.scan_progress['errors'])

    def test_f2_native_success_has_two_actual_collect_records_without_account_raws(self):
        from unittest.mock import patch
        n = self.native()
        raw = json.dumps(listing(self.guard._contract(self.binding)))
        inventory2 = dict(complete=True, rc=0, errors=[], tables=[dict(family='ip', name='private-name')])
        passwd = 'omo-public:x:999:999:DO-NOT-EXPORT-GECOS:/var/lib/omo-public:/usr/sbin/nologin\n'
        group = 'omo-public:x:999:\n'
        values = [passwd, passwd, group, group, '999\n',
                  'omo-public L 1990-01-01 0 99999 7 -1\n'] * 2
        with patch.object(n, '_gate'), patch.object(n, '_text', side_effect=values), \
             patch.object(n, '_scan_threads', return_value=self.observation['thread_scan']), \
             patch.object(n, '_inventory', side_effect=[self.observation['table_list'], inventory2]), \
             patch.object(n, 'now', return_value=NOW), \
             patch.object(self.guard.os, 'geteuid', return_value=0), \
             patch.object(n, 'syntax_check', return_value=dict(known=True, rc=0, stdout='', stderr='')), \
             patch.object(n, 'create', return_value=dict(known=True, rc=0, stdout='', stderr='')), \
             patch.object(n, 'read_owned', return_value=raw), \
             patch.object(self.guard.subprocess, 'Popen') as process:
            result = self.guard.run_guard(self.binding, n, mode='apply')
        self.assertEqual(self.status(result), self.guard.SUCCESS)
        self.assertIn('observations', result['evidence'])
        events = result['evidence']['observations']
        self.assertEqual([e['observation']['table_list']['total_tables'] for e in events], [0, 1])
        self.assertTrue(all(e['observation']['components']['accounts'] == 'COMPLETED' for e in events))
        for secret in ('DO-NOT-EXPORT-GECOS', '1990-01-01', 'private-name', ':x:'):
            self.assertNotIn(secret, json.dumps(result))
        process.assert_not_called()


    def test_f2_native_spawn_failure_is_definitely_not_sent_without_secret(self):
        from unittest.mock import patch
        n = self.native()
        with patch.object(n, '_tool', return_value='/usr/sbin/nft'), \
             patch.object(n, 'now', return_value=NOW), \
             patch.object(self.guard.subprocess, 'Popen', side_effect=OSError('DO-NOT-EXPORT-SECRET')):
            with self.assertRaises(self.guard.MutationNotSent):
                n._run('/usr/sbin/nft', ['-f', '-'], 'fixed', mutating=True)
        self.assertIs(n.commands[0]['process_started'], False)
        self.assertNotIn('DO-NOT-EXPORT-SECRET', json.dumps(n.commands))

    def test_f2_second_collect_failure_cannot_reuse_previous_completed_scan(self):
        from unittest.mock import patch
        n = self.native()
        with patch.object(n, '_gate'), \
             patch.object(n, '_account', return_value=self.observation['accounts'][0]), \
             patch.object(n, '_scan_threads', side_effect=[self.observation['thread_scan'], self.guard.GuardRefusal('THREAD_SCAN')]), \
             patch.object(n, '_inventory', return_value=self.observation['table_list']), \
             patch.object(n, 'now', return_value=NOW), \
             patch.object(self.guard.os, 'geteuid', return_value=0), \
             patch.object(n, 'syntax_check', return_value=dict(known=True, rc=0, stdout='', stderr='')), \
             patch.object(n, 'create') as create, patch.object(self.guard.subprocess, 'Popen') as process:
            result = self.guard.run_guard(self.binding, n, mode='apply')
        self.assertEqual(self.status(result), 'REFUSED')
        self.assertIn('observations', result['evidence'])
        observations = result['evidence']['observations']
        self.assertEqual(observations[0]['observation']['thread_scan']['counts']['real'], 0)
        self.assertIsNone(observations[1]['observation']['thread_scan']['counts']['real'])
        self.assertEqual(observations[1]['observation']['components']['thread_scan'], 'FAILED')
        self.assertEqual(observations[1]['observation']['components']['table_list'], 'NOT_STARTED')
        self.assertIn('mutation', result['evidence'])
        self.assertIs(result['evidence']['mutation']['call_attempted'], False)
        create.assert_not_called()
        process.assert_not_called()

    def test_f2_check_and_mutation_actual_results_are_projected_without_outputs(self):
        f = self.fake()
        f.check_result['stderr'] = 'DO-NOT-EXPORT-SECRET'
        result = self.run_guard(f, mode='apply')
        self.assertEqual(self.status(result), 'REFUSED')
        self.assertIn('syntax_check', result['evidence'])
        self.assertEqual(result['evidence']['syntax_check']['result']['rc'], 0)
        self.assertIs(result['evidence']['syntax_check']['result']['stderr_empty'], False)
        self.assertNotIn('DO-NOT-EXPORT-SECRET', json.dumps(result))
        f = self.fake()
        f.create_result['rc'] = 7
        f.create_result['unknown'] = 'DO-NOT-EXPORT-SECRET'
        result = self.run_guard(f, mode='apply')
        self.assertEqual(self.status(result), self.guard.UNKNOWN)
        self.assertEqual(result['evidence']['mutation']['result']['rc'], 7)
        self.assertNotIn('DO-NOT-EXPORT-SECRET', json.dumps(result))

    def test_f2_untrusted_adapter_metadata_commands_and_exception_text_are_redacted(self):
        f = self.fake()
        f.commands = [dict(argv=['/usr/sbin/nft', '--version'], started_at='DO-NOT-EXPORT-SECRET',
                           exit=1, diagnostic='DO-NOT-EXPORT-SECRET', stderr='DO-NOT-EXPORT-SECRET'),
                      dict(argv=['DO-NOT-EXPORT-SECRET'], exit=1)]
        f.describe = lambda: dict(kind='FAKE_NATIVE_SYNTHETIC_ONLY', source_sha256='a' * 64,
            tools={'/usr/sbin/nft': dict(sha256='1' * 64, resolved='DO-NOT-EXPORT-SECRET'),
                   'DO-NOT-EXPORT-SECRET': {'extra': 'DO-NOT-EXPORT-SECRET'}}, extra='DO-NOT-EXPORT-SECRET')
        f.collect = lambda _: (_ for _ in ()).throw(PermissionError('DO-NOT-EXPORT-SECRET'))
        result = self.run_guard(f)
        self.assertEqual(self.status(result), 'REFUSED')
        self.assertNotIn('DO-NOT-EXPORT-SECRET', json.dumps(result))
        self.assertEqual(len(result['evidence']['commands']), 1)


class NativePgidLifecycleTests(unittest.TestCase):
    """Only simulated direct children; never inspect or signal a real process."""
    setUp = GuardContractTests.setUp

    def pgid_case(self, case):
        from contextlib import ExitStack
        from types import SimpleNamespace
        from unittest.mock import Mock, patch
        g = self.guard
        native = object.__new__(g.LinuxNative)
        native.commands = []
        proc = Mock(pid=77)
        proc.stdin, proc.stdout, proc.stderr = (Mock(), Mock(), Mock())
        for fd, stream in enumerate((proc.stdin, proc.stdout, proc.stderr), 10):
            stream.fileno.return_value = fd
        selector = Mock()
        events = []
        state = dict(reaped=False, unknown=False)
        timeout = case.startswith(('timeout', 'kill-', 'reap-'))
        selector.get_map.return_value = {'stdout': 1} if timeout else {}
        if case in {'decode-out', 'decode-err', 'output-limit', 'read-error'}:
            selector.get_map.side_effect = [{'stream': 1}, {}]
            name = 'stderr' if case == 'decode-err' else 'stdout'
            selector.select.return_value = [(SimpleNamespace(data=name, fd=11, fileobj=proc.stdout), 1)]
        def poll():
            events.append('poll')
            if case in {'timeout-poll-oserror', 'timeout-poll-runtime'}:
                state.update(reaped=True, unknown=True)
                raise (OSError('SYNTHETIC-PRIVATE') if case.endswith('oserror') else RuntimeError('SYNTHETIC-PRIVATE'))
            if case in {'timeout-reaped', 'output-limit'}:
                state['reaped'] = True
                return 0
            return 0 if state['reaped'] else None
        def wait(**kwargs):
            events.append(('wait', kwargs))
            if case in {'wait-oserror', 'wait-runtime', 'wait-timeout'}:
                state.update(reaped=True, unknown=True)
                if case == 'wait-timeout':
                    raise g.subprocess.TimeoutExpired('SYNTHETIC-PRIVATE', 1)
                raise (OSError('SYNTHETIC-PRIVATE') if case.endswith('oserror') else RuntimeError('SYNTHETIC-PRIVATE'))
            if case == 'reap-error':
                state['unknown'] = True
                raise g.subprocess.TimeoutExpired('SYNTHETIC-PRIVATE', 1)
            state['reaped'] = True
            return -9 if timeout or case.startswith('register-') or case == 'selector-init' else 0
        def kill(*args):
            events.append(('kill', args, dict(state)))
            if case == 'kill-error':
                raise OSError('SYNTHETIC-PRIVATE')
        proc.poll.side_effect, proc.wait.side_effect = poll, wait
        if case.startswith('register-'):
            index = int(case[-1])
            selector.register.side_effect = [None] * index + [RuntimeError('SYNTHETIC-PRIVATE')]
        if case in {'selector-close', 'timeout-selector-close'}:
            selector.close.side_effect = RuntimeError('SYNTHETIC-PRIVATE')
        if case == 'stream-close':
            proc.stdin.close.side_effect = RuntimeError('SYNTHETIC-PRIVATE')
        policy = g.signal.SIG_IGN if case == 'sig-ignored' else (lambda *_: None) if case == 'sig-handler' else g.signal.SIG_DFL
        with ExitStack() as stack:
            stack.enter_context(patch.object(native, '_tool', return_value='/usr/sbin/nft'))
            stack.enter_context(patch.object(native, 'now', return_value=NOW))
            popen = stack.enter_context(patch.object(g.subprocess, 'Popen', return_value=proc))
            factory = stack.enter_context(patch.object(g.selectors, 'DefaultSelector', return_value=selector))
            policy_read = stack.enter_context(patch.object(g.signal, 'getsignal', return_value=policy))
            if case == 'sig-error':
                policy_read.side_effect = RuntimeError('SYNTHETIC-PRIVATE')
            if case == 'spawn-error':
                popen.side_effect = OSError('SYNTHETIC-PRIVATE')
            if case == 'selector-init':
                factory.side_effect = RuntimeError('SYNTHETIC-PRIVATE')
            stack.enter_context(patch.object(g.os, 'set_blocking'))
            stack.enter_context(patch.object(g.os, 'write', return_value=5))
            reader = stack.enter_context(patch.object(g.os, 'read', return_value=b'\xff' if case.startswith('decode-') else b'x' * 9))
            if case == 'read-error':
                reader.side_effect = OSError('SYNTHETIC-PRIVATE')
            killer = stack.enter_context(patch.object(g.os, 'killpg', side_effect=kill))
            clock = stack.enter_context(patch.object(g.time, 'monotonic', side_effect=[0, 11] if timeout else None, return_value=0))
            stack.enter_context(patch.object(g, 'MAX_OUTPUT', 8))
            error = result = None
            try:
                result = native._run('/usr/sbin/nft', ['-f', '-'], 'fixed', mutating=True)
            except Exception as exc:
                error = exc
        return SimpleNamespace(native=native, proc=proc, selector=selector, events=events,
                               popen=popen, kill=killer, error=error, result=result)

    def test_native_pgid_signals_require_unreaped_direct_child(self):
        no_signal = ('normal', 'decode-out', 'decode-err', 'timeout-reaped',
                     'timeout-poll-oserror', 'timeout-poll-runtime', 'wait-oserror',
                     'wait-runtime', 'wait-timeout', 'output-limit')
        for case in no_signal + ('timeout-live', 'kill-error', 'reap-error'):
            with self.subTest(case=case):
                r = self.pgid_case(case)
                self.assertIsNone(r.error, 'runner must return fixed unknown instead of leaking transport exceptions')
                if case in no_signal:
                    r.kill.assert_not_called()
                else:
                    r.kill.assert_called_once_with(77, self.guard.signal.SIGKILL)
                    event = next(e for e in r.events if isinstance(e, tuple) and e[0] == 'kill')
                    self.assertEqual(event[2], dict(reaped=False, unknown=False))
                    self.assertEqual(r.proc.wait.call_args.kwargs, {'timeout': 1})
                self.assertEqual(r.result['known'], case == 'normal')
                if case != 'normal':
                    self.assertEqual(r.result, dict(known=False, rc=None, stdout=None, stderr=None))
                self.assertEqual(len(r.native.commands), 1)
                self.assertEqual(r.native.commands[0]['argv'], ['/usr/sbin/nft', '-f', '-'])
                self.assertEqual(self.guard._safe_commands(r.native.commands), r.native.commands)
                self.assertNotIn('SYNTHETIC-PRIVATE', json.dumps(r.native.commands))
                for stream in (r.proc.stdin, r.proc.stdout, r.proc.stderr):
                    stream.close.assert_called_once()

    def test_native_pgid_policy_and_partial_resource_cleanup_fail_closed(self):
        before_spawn = ('sig-ignored', 'sig-handler', 'sig-error', 'spawn-error')
        live_cleanup = ('selector-init', 'register-0', 'register-1', 'register-2', 'read-error', 'timeout-selector-close')
        for case in before_spawn + live_cleanup + ('selector-close', 'stream-close'):
            with self.subTest(case=case):
                r = self.pgid_case(case)
                if case in before_spawn:
                    self.assertIsInstance(r.error, self.guard.MutationNotSent)
                    if case != 'spawn-error':
                        r.popen.assert_not_called()
                    r.kill.assert_not_called()
                    r.proc.wait.assert_not_called()
                else:
                    self.assertIsNone(r.error)
                    self.assertEqual(r.result, dict(known=False, rc=None, stdout=None, stderr=None))
                    r.popen.assert_called_once()
                    if case in live_cleanup:
                        r.kill.assert_called_once_with(77, self.guard.signal.SIGKILL)
                        event = next(e for e in r.events if isinstance(e, tuple) and e[0] == 'kill')
                        self.assertEqual(event[2], dict(reaped=False, unknown=False))
                    else:
                        r.kill.assert_not_called()
                    for stream in (r.proc.stdin, r.proc.stdout, r.proc.stderr):
                        stream.close.assert_called_once()
                self.assertEqual(len(r.native.commands), 1)
                command = r.native.commands[0]
                self.assertEqual(command['process_started'], case not in before_spawn)
                self.assertFalse(command['known'])
                self.assertEqual(command['started_at'], NOW)
                self.assertEqual(command['finished_at'], NOW)
                self.assertEqual(self.guard._safe_commands(r.native.commands), r.native.commands)
                self.assertNotIn('SYNTHETIC-PRIVATE', json.dumps(r.native.commands))


if __name__ == '__main__':
    unittest.main()
