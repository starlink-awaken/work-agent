"""**「台账锚点 vs 实测」** 对账体检的合同测试（hermetic）

⚠⚠⚥ **hermetic** —— ⚠ **夹具自带假锚点表 ＋ 假端点台账 ＋ 假实测事实**
⇒ ⇒ ⚠ **不读真仓、不连任何机器** ⇒ ⇒ ⚠ **两台机跑出来的数必须一样**。

⚠⚠⚥⚠▣ **⚠ 这条测试要钉住的是【四态纪律】** ——
⚠ ① ⚠ **不可达 ≠ 不存在**（⚠ 连不上 ⇒ ⇒ 那一台**不许**被折成「它没有这些服务」）
⚠ ② ⚠ **读不到 ≠ 坏了**（⚠ 身份读不到 ⇒ ⇒ **不可判** ⇒ ⇒ **不许说「台账指错了机器」**）
⚠ ③ ⚠ **台账没登记 ≠ 台账腐**（⚠ 实测多出来的端口 ⇒ ⇒ **只作信息** ⇒ ⇒ **不判红**）

⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ **每加一条判定就红是不许的**。
"""
from __future__ import annotations

import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'studio_ledger_anchor_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

spec = importlib.util.spec_from_file_location('studio_ledger_anchor_audit', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


#: ⚠ **夹具的数必须互不相同**（⚠ 否则换位变异是等价变异 ⇒ ⇒ 必被报 MISSED）
UUID_A = 'AAAAAAAA-1111-2222-3333-444444444444'
UUID_B = 'BBBBBBBB-1111-2222-3333-444444444444'


def _anchors_fixture():
    return {
        'anchors': [
            {
                'anchor_id': 'studio-01',
                'hostname': 'studio-01',
                'identity': {'kind': 'io_platform_uuid', 'value': UUID_A},
                'endpoints': {'primary': '100.74.244.58',
                              'others': ['192.168.77.103']},
            },
            {
                'anchor_id': 'unit-studio-01',
                'hostname': 'unit-studio-01',
                'identity': {'kind': 'io_platform_uuid', 'value': UUID_B},
                'endpoints': {'primary': '192.168.77.112',
                              'others': [{'kind': 'tailscale',
                                          'endpoint': '100.124.50.75'}]},
            },
        ],
    }


def _ledger_fixture():
    return {
        'endpoints': [
            {'id': 'studio-01-omlx', 'host': 'studio-01', 'port': 8000,
             'service': 'omlx', 'bind': '100.74.244.58', 'status': 'active'},
            {'id': 'studio-01-magpie', 'host': 'studio-01', 'port': 3425,
             'service': 'magpie', 'bind': '100.74.244.58', 'status': 'active'},
            {'id': 'unit-studio-01-code-server', 'host': 'unit-studio-01', 'port': 3000,
             'service': 'code-server', 'bind': '*', 'status': 'active'},
            {'id': 'unit-studio-01-splash', 'host': 'unit-studio-01', 'port': 8001,
             'service': 'splash', 'bind': '100.124.50.75', 'status': 'planned'},
        ],
        'hosts': {
            'studio-01': {'id': 'studio-01', 'aliases': ['studio-ts'],
                          'ssh_alias': 'studio-ts'},
            'unit-studio-01': {'id': 'unit-studio-01', 'aliases': ['unit-studio'],
                               'ssh_alias': 'unit-studio'},
        },
    }


def _facts_fixture(studio_ports=(8000, 3425), unit_ports=(3000,)):
    return {
        'hosts': {
            'studio-01': {
                'state': 'READ',
                'detail': '远端脚本跑完了',
                'identity': {'hostname': 'studio-01', 'io_platform_uuid': UUID_A,
                             'addresses': ['192.168.77.103', '100.74.244.58']},
                'listening': [{'bind': '*', 'port': p} for p in studio_ports],
            },
            'unit-studio-01': {
                'state': 'READ',
                'detail': '远端脚本跑完了',
                'identity': {'hostname': 'unit-studio-01', 'io_platform_uuid': UUID_B,
                             'addresses': ['192.168.77.112', '100.124.50.75']},
                'listening': [{'bind': '*', 'port': p} for p in unit_ports],
            },
        },
        'summary': {'requested': 2, 'reachable': 2, 'unreachable': 0},
    }


def _anchors_map():
    """⚠ **锚点表的【映射】形态**（⚠ 与 `load_anchors` 的返回一致）。"""
    return {anchor['anchor_id']: anchor for anchor in _anchors_fixture()['anchors']}


def _rows(facts, anchors=None, ledger=None):
    return mod.compare(anchors if anchors is not None else _anchors_map(),
                       ledger if ledger is not None else _ledger_fixture(),
                       facts)


def _faces(rows, face):
    return [row for row in rows if row['face'] == face]


class EndpointFaceContract(unittest.TestCase):
    """⚠ **端点面** —— ⚠ 台账说在跑的，是不是真在跑。"""

    def test_an_active_endpoint_that_is_listening_is_green(self):
        rows = _rows(_facts_fixture())
        green = [r for r in _faces(rows, 'endpoint')
                 if r['level'] == mod.GREEN and r['host'] == 'studio-01']
        self.assertTrue(green)
        self.assertEqual({r['key'] for r in green}, {'8000', '3425'})

    def test_an_active_endpoint_that_is_not_listening_is_red(self):
        rows = _rows(_facts_fixture(studio_ports=(3425,)))
        red = [r for r in _faces(rows, 'endpoint') if r['level'] == mod.RED]
        self.assertEqual(len(red), 1)
        self.assertEqual(red[0]['key'], '8000')
        self.assertEqual(red[0]['service'], 'omlx')
        self.assertEqual(mod.decide(rows), 'drift')

    def test_a_non_active_ledger_row_is_information_not_drift(self):
        """⚠⚠⚥ **⚠ 台账标 `planned` 的端点不在听 ⇒ 不构成漂移**。"""
        rows = _rows(_facts_fixture(unit_ports=(3000,)))
        for row in _faces(rows, 'endpoint'):
            if row['key'] == '8001':
                self.assertNotEqual(row['level'], mod.RED)
                self.assertEqual(row['level'], mod.INFO)

    def test_a_measured_port_that_the_ledger_does_not_know_is_information(self):
        """⚠⚠⚥ **⚠ 台账没登记 ≠ 台账腐**（⚠ 不判红）。"""
        rows = _rows(_facts_fixture(studio_ports=(8000, 3425, 7890)))
        rows_port = _faces(rows, 'unregistered_port')
        self.assertTrue(rows_port)
        for row in rows_port:
            self.assertEqual(row['level'], mod.INFO)
            self.assertIn(7890, row['ports'])
        self.assertEqual(mod.decide(rows), 'aligned')


class IdentityFaceContract(unittest.TestCase):
    """⚠ **身份面** —— ⚠ 是不是同一台机器。"""

    def test_the_same_physical_identity_is_green(self):
        rows = _rows(_facts_fixture())
        identity = _faces(rows, 'identity')
        self.assertEqual([r['level'] for r in identity], [mod.GREEN, mod.GREEN])

    def test_a_different_physical_identity_is_yellow_not_red(self):
        facts = _facts_fixture()
        facts['hosts']['studio-01']['identity']['io_platform_uuid'] = UUID_B
        rows = _rows(facts)
        row = [r for r in _faces(rows, 'identity') if r['host'] == 'studio-01'][0]
        self.assertEqual(row['state'], mod.MISMATCH)
        self.assertEqual(row['level'], mod.YELLOW)

    def test_an_unreadable_physical_identity_is_unjudgeable(self):
        """⚠⚠⚥ **⚠ 读不到 ≠ 不同**（⚠ 不可判 ≠ 「台账指错了机器」）。"""
        facts = _facts_fixture()
        facts['hosts']['studio-01']['identity'].pop('io_platform_uuid')
        rows = _rows(facts)
        row = [r for r in _faces(rows, 'identity') if r['host'] == 'studio-01'][0]
        self.assertEqual(row['state'], mod.UNJUDGEABLE)
        self.assertNotEqual(row['state'], mod.MISMATCH)
        self.assertEqual(mod.decide(rows), 'unjudgeable')

    def test_a_missing_anchor_leaves_the_identity_unjudgeable(self):
        rows = _rows(_facts_fixture(), anchors={'anchors': []})
        for row in _faces(rows, 'identity'):
            self.assertEqual(row['state'], mod.UNJUDGEABLE)

    def test_a_different_hostname_is_information_only(self):
        """⚠⚠⚥ **⚠ 名字可改**（⚠ 是不是同一台机由物理身份面说了算）。"""
        facts = _facts_fixture()
        facts['hosts']['studio-01']['identity']['hostname'] = 'xiamingacStudio'
        rows = _rows(facts)
        row = [r for r in _faces(rows, 'hostname') if r['host'] == 'studio-01'][0]
        self.assertEqual(row['level'], mod.INFO)
        self.assertEqual(mod.decide(rows), 'aligned')

    def test_a_stale_ledger_address_is_yellow(self):
        facts = _facts_fixture()
        facts['hosts']['studio-01']['identity']['addresses'] = ['100.74.244.58']
        rows = _rows(facts)
        row = [r for r in _faces(rows, 'address')
               if r['host'] == 'studio-01' and r['key'] == '192.168.77.103'][0]
        self.assertEqual(row['state'], mod.MISSING)
        self.assertEqual(row['level'], mod.YELLOW)


class UnreachableContract(unittest.TestCase):
    """⚠⚠⚥⚠▣ **⚠ 不可达 ≠ 不存在** —— ⚠ 本仓的头号病。"""

    def test_an_unreachable_host_is_unjudgeable_not_absent(self):
        facts = _facts_fixture()
        facts['hosts']['studio-01'] = {'state': 'UNREACHABLE', 'detail': 'SSH 超时',
                                       'identity': {}, 'listening': []}
        rows = _rows(facts)
        row = [r for r in rows if r['host'] == 'studio-01'][0]
        self.assertEqual(row['state'], mod.UNJUDGEABLE)
        self.assertEqual(row['face'], 'host')

    def test_an_unreachable_host_produces_no_endpoint_findings(self):
        """⚠⚠⚥ **⚠ 不许把「没读到」写成「它没有这些服务」**。"""
        facts = _facts_fixture()
        facts['hosts']['studio-01'] = {'state': 'UNREACHABLE', 'detail': 'SSH 超时',
                                       'identity': {}, 'listening': []}
        rows = _rows(facts)
        self.assertEqual([r for r in _faces(rows, 'endpoint')
                          if r['host'] == 'studio-01'], [])

    def test_an_unreachable_host_makes_the_verdict_unjudgeable(self):
        """⚠⚠⚥ **⚠ 不可判不许折成「一致」**。"""
        facts = _facts_fixture()
        facts['hosts']['studio-01'] = {'state': 'UNREACHABLE', 'detail': 'SSH 超时',
                                       'identity': {}, 'listening': []}
        rows = _rows(facts)
        self.assertEqual(mod.decide(rows), 'unjudgeable')

    def test_an_unreachable_host_does_not_erase_the_other_one(self):
        facts = _facts_fixture()
        facts['hosts']['studio-01'] = {'state': 'UNREACHABLE', 'detail': 'SSH 超时',
                                       'identity': {}, 'listening': []}
        rows = _rows(facts)
        other = [r for r in _faces(rows, 'endpoint') if r['host'] == 'unit-studio-01']
        self.assertTrue(other)


class DecideContract(unittest.TestCase):
    """⚠ **裁决的优先级**（⚠ 红 > 不可判 > 一致）。"""

    def test_red_beats_unjudgeable(self):
        rows = [{'level': mod.RED, 'state': mod.MISSING},
                {'level': mod.INFO, 'state': mod.UNJUDGEABLE}]
        self.assertEqual(mod.decide(rows), 'drift')

    def test_unjudgeable_beats_aligned(self):
        rows = [{'level': mod.GREEN, 'state': mod.MATCH},
                {'level': mod.INFO, 'state': mod.UNJUDGEABLE}]
        self.assertEqual(mod.decide(rows), 'unjudgeable')

    def test_only_green_is_aligned(self):
        rows = [{'level': mod.GREEN, 'state': mod.MATCH}]
        self.assertEqual(mod.decide(rows), 'aligned')

    def test_levels_and_states_are_counted_separately(self):
        """⚠⚠⚥ **⚠ 两个面分开报**（⚠ 不许折成一个数）。"""
        rows = [{'level': mod.RED, 'state': mod.MISSING},
                {'level': mod.INFO, 'state': mod.UNJUDGEABLE}]
        levels, states = mod.summarize(rows)
        self.assertEqual(levels, {mod.RED: 1, mod.INFO: 1})
        self.assertEqual(states, {mod.MISSING: 1, mod.UNJUDGEABLE: 1})


class LoadingContract(unittest.TestCase):
    """⚠ **读不到就如实说读不到**（⚠ 不许折成「空」）。"""

    def test_a_missing_anchor_file_is_reported_as_missing(self):
        anchors, err = mod.load_anchors('/nonexistent/repo-root')
        self.assertIsNone(anchors)
        self.assertTrue(err)
        self.assertIn('machine-anchors.json', err)

    def test_an_anchor_file_without_anchors_yields_an_empty_map(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'config').mkdir()
            (root / 'config' / 'machine-anchors.json').write_text(
                json.dumps({'schema_version': 'x'}), encoding='utf-8')
            anchors, err = mod.load_anchors(root)
            self.assertIsNone(err)
            self.assertEqual(anchors, {})

    def test_endpoints_are_scoped_by_host(self):
        """⚠⚠⚥ **⚠ 一台的端点不许算到另一台头上**。"""
        rows = _rows(_facts_fixture())
        studio_endpoints = {r['key'] for r in _faces(rows, 'endpoint')
                            if r['host'] == 'studio-01'}
        unit_endpoints = {r['key'] for r in _faces(rows, 'endpoint')
                          if r['host'] == 'unit-studio-01'}
        self.assertEqual(studio_endpoints, {'8000', '3425'})
        self.assertEqual(unit_endpoints, {'3000', '8001'})


class CommandLineContract(unittest.TestCase):
    """⚠ **命令行面**（⚠ 判定在 payload 里 · ⚠ 退出码默认恒 0）。"""

    def _make_tree(self, tmp, facts):
        root = Path(tmp) / 'repo'
        (root / 'config').mkdir(parents=True)
        (root / 'config' / 'machine-anchors.json').write_text(
            json.dumps(_anchors_fixture()), encoding='utf-8')
        fleet = Path(tmp) / 'fleet-ops'
        (fleet / 'generated').mkdir(parents=True)
        (fleet / 'generated' / 'ports.json').write_text(
            json.dumps({'endpoints': _ledger_fixture()['endpoints']}), encoding='utf-8')
        (fleet / 'generated' / 'nodes.json').write_text(
            json.dumps({'nodes': []}), encoding='utf-8')
        facts_path = Path(tmp) / 'facts.json'
        facts_path.write_text(json.dumps(facts), encoding='utf-8')
        return root, fleet, facts_path

    def _run(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = mod.main(argv)
        return code, buffer.getvalue()

    def test_an_aligned_tree_reports_aligned_and_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, fleet, facts = self._make_tree(tmp, _facts_fixture())
            code, out = self._run(['--json', '--repo-root', str(root),
                                   '--fleet-ops-dir', str(fleet),
                                   '--facts-file', str(facts)])
            payload = json.loads(out)
            self.assertEqual(payload['verdict'], 'aligned')
            self.assertEqual(code, 0)

    def test_a_drifted_tree_reports_drift(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, fleet, facts = self._make_tree(tmp, _facts_fixture(studio_ports=(3425,)))
            code, out = self._run(['--json', '--repo-root', str(root),
                                   '--fleet-ops-dir', str(fleet),
                                   '--facts-file', str(facts)])
            payload = json.loads(out)
            self.assertEqual(payload['verdict'], 'drift')
            self.assertEqual(code, 0, '⚠ 默认退出码恒 0（判定在 payload 里）')

    def test_the_strict_flag_turns_red_into_a_nonzero_exit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, fleet, facts = self._make_tree(tmp, _facts_fixture(studio_ports=(3425,)))
            code, _out = self._run(['--json', '--strict', '--repo-root', str(root),
                                    '--fleet-ops-dir', str(fleet),
                                    '--facts-file', str(facts)])
            self.assertEqual(code, 1)

    def test_a_missing_facts_file_is_unjudgeable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, fleet, _facts = self._make_tree(tmp, _facts_fixture())
            code, out = self._run(['--json', '--repo-root', str(root),
                                   '--fleet-ops-dir', str(fleet),
                                   '--facts-file', str(Path(tmp) / 'nope.json')])
            self.assertEqual(json.loads(out)['verdict'], 'unjudgeable')
            self.assertEqual(code, 0)

    def test_the_audit_does_not_write_to_the_ledger_or_the_anchor_table(self):
        """⚠⚠⚥ **⚠ 只读**（⚠ 体检不许改它体检的东西）。"""
        with tempfile.TemporaryDirectory() as tmp:
            root, fleet, facts = self._make_tree(tmp, _facts_fixture())
            anchors_path = root / 'config' / 'machine-anchors.json'
            ports_path = fleet / 'generated' / 'ports.json'
            before = (anchors_path.read_bytes(), ports_path.read_bytes())
            self._run(['--json', '--repo-root', str(root), '--fleet-ops-dir', str(fleet),
                       '--facts-file', str(facts)])
            after = (anchors_path.read_bytes(), ports_path.read_bytes())
            self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()
