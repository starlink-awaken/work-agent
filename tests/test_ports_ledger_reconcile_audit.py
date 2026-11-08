"""**端口语义索引 × fleet-ops 端点台账** 对账器的合同测试（hermetic）

⚠⚠⚥ **hermetic** —— ⚠ **夹具自带假台账 ＋ 假本表 ＋ 假仓根**
⇒ ⇒ ⚠ **不读真仓** ⇒ ⇒ ⚠ **两台机跑出来的数必须一样**。

⚠⚠⚥ **真仓只钉关系，不钉绝对数** —— ⚠ **每加一条判定就红是不许的**。

⚠⚠⚥⚠§ **⚠ 夹具的数必须【互不相同】** ——
   ⇒ ⇒ ⚠ **两个面的数值相同 ⇒ ⇒ 换位变异是【等价变异】⇒ ⇒ 必被报 MISSED**
   ⇒ ⇒ ⚠ **而等价变异不算** ⇒ ⚠ **夹具这里必须错开**
   ⇒ ⇒ ⚠ 本夹具：端口 **18081 / 4000 / 8000 / 9222 / 5000** · 服务名各不相同
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'ports_ledger_reconcile_audit.py'

sys.path.insert(0, str(ROOT / 'scripts'))

spec = importlib.util.spec_from_file_location('ports_ledger_reconcile_audit', SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _ledger_fixture():
    """假台账：机器带 aliases（对齐 fleet-ops 生成投影的形状）。"""
    return {
        'endpoints': [
            {'id': 'control-01-aetherforge', 'host': 'control-01', 'port': 4000,
             'service': 'aetherforge-gateway', 'bind': '100.64.110.118', 'status': 'active'},
            {'id': 'control-01-omlx-embed', 'host': 'control-01', 'port': 18700,
             'service': 'omlx-embed', 'bind': '*', 'status': 'active'},
            {'id': 'infer-01-omlx-tunnel-unit', 'host': 'infer-01', 'port': 18081,
             'service': 'omlx-tunnel-unit', 'bind': '127.0.0.1', 'status': 'active'},
            {'id': 'studio-01-magpie', 'host': 'studio-01', 'port': 3425,
             'service': 'magpie', 'bind': '100.74.244.58', 'status': 'active'},
            {'id': 'unit-studio-01-code-server', 'host': 'unit-studio-01', 'port': 3000,
             'service': 'code-server', 'bind': '*', 'status': 'active'},
        ],
        'hosts': {
            'control-01': {'id': 'control-01', 'aliases': ['mini', 'mini-ts'],
                           'ssh_alias': 'mini-ts', 'tailnet_ip': '100.64.110.118'},
            'infer-01': {'id': 'infer-01', 'aliases': ['mbp'], 'ssh_alias': 'mbp-ts',
                         'tailnet_ip': '100.68.80.44'},
            'studio-01': {'id': 'studio-01', 'aliases': ['studio'], 'ssh_alias': 'studio-ts',
                          'tailnet_ip': '100.74.244.58'},
            'unit-studio-01': {'id': 'unit-studio-01', 'aliases': ['unit-studio'],
                               'ssh_alias': 'unit-studio-ts', 'tailnet_ip': '100.124.50.75'},
        },
    }


def _ports_fixture(entries):
    return {
        'schema_version': 'work-agent.ports/v1',
        'scope_note': '本表不覆盖、不复制、不替代 omostation 的 port-registry.yaml。',
        'external_registries': [
            {'name': 'omostation', 'path': '~/Workspace/protocols/port-registry.yaml',
             'scope': 'eCOS 体系自身', 'relationship': 'reference-only'},
        ],
        'ports': entries,
    }


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / 'work-agent'
        (self.repo / 'config').mkdir(parents=True)
        self.fleet = Path(self.tmp.name) / 'fleet-ops'
        (self.fleet / 'generated').mkdir(parents=True)
        self.addCleanup(self.tmp.cleanup)

    def _write(self, ports_entries, ledger=None):
        (self.repo / 'config' / 'ports.json').write_text(
            json.dumps(_ports_fixture(ports_entries), ensure_ascii=False), encoding='utf-8')
        led = ledger if ledger is not None else _ledger_fixture()
        (self.fleet / 'generated' / 'ports.json').write_text(
            json.dumps({'endpoints': led['endpoints']}, ensure_ascii=False), encoding='utf-8')
        (self.fleet / 'generated' / 'nodes.json').write_text(
            json.dumps({'nodes': list(led['hosts'].values())}, ensure_ascii=False), encoding='utf-8')
        return led

    def _run(self, argv=None):
        return mod.main(['--fleet-ops-dir', str(self.fleet), '--repo-root', str(self.repo)]
                         + (argv or []))

    # ── 判定面 ────────────────────────────────────────────────────────────
    def test_matched_endpoint_is_green(self):
        self._write([{'port': 4000, 'asset_id': 'mini', 'service': 'aetherforge-gateway',
                      'bind': '127.0.0.1 + tailnet', 'status': 'active'}])
        rc = self._run(['--json'])
        self.assertEqual(rc, 0)

    def test_alias_maps_asset_id_to_ledger_host(self):
        """本表用别名 `mini`，台账用机器 id `control-01` ⇒ 必须能对上。"""
        self._write([{'port': 18700, 'asset_id': 'mini', 'service': 'omlx-embed',
                      'bind': '*', 'status': 'active'}])
        led = _ledger_fixture()
        alias_map = mod.build_alias_map(led['hosts'])
        self.assertEqual(alias_map.get('mini'), 'control-01')
        self.assertEqual(alias_map.get('mbp'), 'infer-01')
        self.assertEqual(alias_map.get('studio'), 'studio-01')

    def test_active_entry_absent_from_ledger_is_red_drift(self):
        """本表声称 active、台账查无此端点 ⇒ 真漂移 ⇒ 必须判红。

        ⚠ 退出码惯例：**默认恒返回 0**（判定在 payload 里）⇒ 「红了」用 `--strict` 才退 1。
        """
        self._write([{'port': 8000, 'asset_id': 'mini', 'service': 'omlx',
                      'bind': '127.0.0.1', 'status': 'active'}])
        self.assertEqual(self._run(['--json']), 0)          # 默认不因红而退
        self.assertEqual(self._run(['--json', '--strict']), 1)  # --strict ⇒ 红了就退

    def test_default_run_reports_drift_in_payload_not_by_exit_code(self):
        """⚠ 仓内体检惯例：判定走 payload，退出码恒 0 ⇒ 日读包才收得下。"""
        import io
        import contextlib
        self._write([{'port': 8000, 'asset_id': 'mini', 'service': 'omlx',
                      'bind': '127.0.0.1', 'status': 'active'}])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self._run(['--json'])
        payload = json.loads(buf.getvalue())
        self.assertEqual(rc, 0)
        self.assertEqual(payload['verdict'], 'drift')

    def test_inactive_entry_absent_from_ledger_is_known_gap_not_red(self):
        """本表已自标 inactive ⇒ 台账没有它是【已知历史登记】⇒ 不该红。"""
        self._write([{'port': 8000, 'asset_id': 'mini', 'service': 'omlx',
                      'bind': '127.0.0.1', 'status': 'inactive'}])
        rc = self._run(['--json', '--strict'])
        self.assertEqual(rc, 0)

    def test_service_conflict_on_same_host_and_port_is_red(self):
        """同机同端口两个服务名 ⇒ 必须人工裁决 ⇒ 红。"""
        led = _ledger_fixture()
        led['endpoints'][2] = dict(led['endpoints'][2], service='omlx-smart-gateway')
        self._write([{'port': 18081, 'asset_id': 'mbp', 'service': 'omlx-tunnel-unit',
                      'bind': '127.0.0.1', 'status': 'active'}], led)
        rc = self._run(['--json', '--strict'])
        self.assertEqual(rc, 1)

    def test_unknown_asset_id_is_red(self):
        """本表里的机器台账不认 ⇒ 红（要么机器没登记，要么名字不对）。"""
        self._write([{'port': 9222, 'asset_id': 'ghost-host', 'service': 'chrome-remote-debugging',
                      'bind': '*', 'status': 'active'}])
        rc = self._run(['--json', '--strict'])
        self.assertEqual(rc, 1)

    def test_ledger_only_entry_is_info_not_red(self):
        """台账是事实全集、本表是语义子集 ⇒ 台账多出来的条目不判红。"""
        self._write([{'port': 4000, 'asset_id': 'mini', 'service': 'aetherforge-gateway',
                      'bind': '100.64.110.118', 'status': 'active'}])
        rc = self._run(['--json', '--strict'])
        self.assertEqual(rc, 0)

    def test_unreadable_ledger_is_unjudgeable_not_silent_green(self):
        """⚠ 读不到 ≠ 没漂移 ⇒ payload 报 `unjudgeable`；`--strict` 才退 2。"""
        import io
        import contextlib
        self._write([{'port': 4000, 'asset_id': 'mini', 'service': 'aetherforge-gateway',
                      'bind': '*', 'status': 'active'}])
        (self.fleet / 'generated' / 'ports.json').write_text('{not json', encoding='utf-8')
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self._run(['--json'])
        payload = json.loads(buf.getvalue())
        self.assertEqual(rc, 0)
        self.assertEqual(payload['verdict'], 'unjudgeable')
        self.assertEqual(self._run(['--json', '--strict']), 2)

    def test_json_output_carries_provenance_and_counts(self):
        self._write([{'port': 5000, 'asset_id': 'mini', 'service': 'nas-admin-api',
                      'bind': '*', 'status': 'unreachable'}])
        import io
        import contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = self._run(['--json'])
        payload = json.loads(buf.getvalue())
        self.assertEqual(rc, 0)
        self.assertEqual(payload['verdict'], 'aligned')
        self.assertIn('provenance', payload)
        self.assertIn('counts', payload)
        self.assertIn('findings', payload)

    def test_reconcile_findings_carry_machine_and_port(self):
        self._write([{'port': 8000, 'asset_id': 'mini', 'service': 'omlx',
                      'bind': '127.0.0.1', 'status': 'active'}])
        led = _ledger_fixture()
        alias_map = mod.build_alias_map(led['hosts'])
        findings = mod.reconcile(_ports_fixture(
            [{'port': 8000, 'asset_id': 'mini', 'service': 'omlx',
              'bind': '127.0.0.1', 'status': 'active'}]), led, alias_map)
        reds = [f for f in findings if f['level'] == mod.RED]
        self.assertEqual(len(reds), 1)
        self.assertEqual(reds[0]['code'], 'not_in_ledger')
        self.assertEqual(reds[0]['host'], 'control-01')
        self.assertEqual(reds[0]['port'], 8000)


if __name__ == '__main__':
    unittest.main()
