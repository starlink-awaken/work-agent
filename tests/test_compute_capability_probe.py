"""算力层只读探针的合同测试。

这个探针回答的是「谁有什么能力」＋「能不能用」——
它自己的合同测试必须守住**这一轮反复出现的那几条**：

  * **登记 ≠ 采集授权** —— 未授权的资产**一个都不许碰**，探针还要**自查**
  * **读不到 ≠ 0** —— 声明处读不到时，报数是 `None` 而不是「0 台」
  * **矛盾判红、缺口不判红** —— TTL 过期 / 可达却没给动作 是**缺口**；
    重复 asset_id / 授权了却没动作 才是**矛盾**
  * **差集才是真缺口** —— 只在一处出现的机器要报出来
  * **只读** —— 不写文件；默认不开 socket、不 ssh；SSH 探测远端**只跑 `true`**
"""
from __future__ import annotations

import contextlib
import datetime
import importlib.util
import io
import json
import os
import sys
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / 'scripts'))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源
SCRIPT = ROOT / 'scripts' / 'compute_capability_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('compute_capability_probe',
                                                  SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()

ASSETS = [
    {'asset_id': 'mini', 'kind': 'physical', 'domain': 'home',
     'ssh_alias': None, 'reachability': 'LOCAL_VERIFIED',
     'collection_policy': 'authorized_read_only',
     'allowed_actions': ['read_system_facts'], 'observed_specs': {'os': 'macOS'},
     'observed_at': '2026-10-19T14:26:09Z', 'control': 'UNKNOWN',
     'billing': 'UNKNOWN', 'backup': 'UNKNOWN'},
    {'asset_id': 'mbp', 'kind': 'physical', 'domain': 'home',
     'ssh_alias': 'mbp', 'reachability': 'SSH_VERIFIED',
     'collection_policy': 'authorized_read_only',
     'allowed_actions': ['read_system_facts'], 'observed_specs': {'os': 'macOS'},
     'observed_at': '2026-10-19T14:26:09Z', 'control': 'UNKNOWN',
     'billing': 'UNKNOWN', 'backup': 'UNKNOWN'},
    {'asset_id': 'y7000p', 'kind': 'physical', 'domain': 'home',
     'ssh_alias': 'y7000p', 'reachability': 'SSH_VERIFIED',
     'collection_policy': 'skip_pending_authorization',
     'allowed_actions': [], 'observed_specs': {}, 'observed_at': None,
     'control': 'UNKNOWN', 'billing': 'UNKNOWN', 'backup': 'UNKNOWN'},
    {'asset_id': 'um870', 'kind': 'physical', 'domain': 'work_lab',
     'ssh_alias': None, 'reachability': 'UNKNOWN',
     'collection_policy': 'skip_pending_authorization',
     'allowed_actions': [], 'observed_specs': {}, 'observed_at': None,
     'control': 'UNKNOWN', 'billing': 'UNKNOWN', 'backup': 'UNKNOWN'},
    # ⚠ **域外但策略写着已授权** —— 这种最危险：域的边界优先于策略
    {'asset_id': 'um870-vm101', 'kind': 'vm', 'domain': 'work_lab',
     'ssh_alias': 'um870-vm101', 'reachability': 'SSH_VERIFIED',
     'collection_policy': 'authorized_read_only',
     'allowed_actions': ['read_system_facts'], 'observed_specs': {'os': 'Debian'},
     'observed_at': '2026-10-20T11:18:53Z', 'control': 'UNKNOWN',
     'billing': 'UNKNOWN', 'backup': 'UNKNOWN'},
    # 与 `bot-01` 是**同族**（编号对应、逐机无线 —— §5.14 实测）
    {'asset_id': 'intel-mini-01', 'kind': 'physical', 'domain': 'home',
     'ssh_alias': None, 'reachability': 'UNKNOWN',
     'collection_policy': 'skip_pending_authorization',
     'allowed_actions': [], 'observed_specs': {}, 'observed_at': None,
     'control': 'UNKNOWN', 'billing': 'UNKNOWN', 'backup': 'UNKNOWN'},
]

NODES_YAML = """status: active
lifecycle: ssot
---
version: 1
kind: compute_node_registry
nodes:
  - id: local-mac
    type: host
  - id: macmini
    type: host
  - id: y7000p
    type: host
"""

ENGINES_YAML = """status: active
---
version: 1
kind: compute_engine_registry
engines:
  - id: engine-omlx-local
    node_ref: local-mac
  - id: engine-ollama-macmini
    node_ref: macmini
"""

SERVICES_YAML = """nodes:
  mbp:
    host: 127.0.0.1
  macmini:
    host: 100.64.110.118
  y7000p:
    host: 100.64.43.36
services:
  gateway: {}
  omlxc: {}
capabilities:
  向量: embedding
"""

OMLXC_TOML = """[[backends]]
id = "macmini-m4pro-24g-lm_studio"
node_id = "macmini-m4pro-24g"
base_url = "http://100.64.110.118:1234"
"""


# ⚠⚠⚠ **§5.52：PyYAML 是这几层的硬依赖**（`scripts/compute_capability_probe.py` /
# `scripts/goal_vision_probe.py` 都 `import yaml`）⇒ 缺 PyYAML 的机器上
# **整层不可用**。
# ⇒ 按本仓 doctrine：**缺口不判红、读不到 ≠ 0** ⇒ **显式 skip 并写明理由**，
#   而不是让这些断言变成红（那是「环境问题冒充代码问题」），
#   **也不是**静默地「0 条也算通过」。
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:  # pragma: no cover - 取决于机器装没装
    HAVE_YAML = False

requires_yaml = unittest.skipUnless(
    HAVE_YAML, '缺 PyYAML ⇒ 这一层**不可用**（**不可用 ≠ 通过**）')


# ⚠⚠⚠ **§5.52：TOML 解析是 3.11+ 的标准库**（`tomllib`）⇒
# MBP 的**系统 `python3` 是 3.9** ⇒ **这一层在 3.9 上不可用**。
# ⇒ 按 doctrine「**缺口不判红、读不到 ≠ 0**」⇒ **显式 skip 并写明理由**。
try:
    import tomllib  # noqa: F401
    HAVE_TOMLLIB = True
except ImportError:  # pragma: no cover - 取决于机器的解释器版本
    HAVE_TOMLLIB = False

requires_tomllib = unittest.skipUnless(
    HAVE_TOMLLIB, '本解释器无 tomllib（3.11+ 才有）⇒ TOML 层**不可用**（**不可用 ≠ 通过**）')


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        base = Path(self._tmp.name)
        self.repo = base / 'repo'
        (self.repo / 'config').mkdir(parents=True)
        (self.repo / 'scripts' / 'ops_engine' / 'config').mkdir(parents=True)
        self.write_assets()
        self.write_pool()
        self.omo = base / 'omo'
        self.omo.mkdir()
        (self.omo / 'nodes.yaml').write_text(NODES_YAML, encoding='utf-8')
        (self.omo / 'engines.yaml').write_text(ENGINES_YAML, encoding='utf-8')
        self.lops = base / 'lops'
        self.lops.mkdir()
        (self.lops / 'services.yaml').write_text(SERVICES_YAML, encoding='utf-8')
        (self.lops / 'services.macmini.yaml').write_text(SERVICES_YAML,
                                                         encoding='utf-8')
        self.omlxcd = base / 'config.toml'
        self.omlxcd.write_text(OMLXC_TOML, encoding='utf-8')
        self.missing = base / 'nowhere'

    def write(self, rel, text):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def write_assets(self, assets=None):
        data = {
            'schema_version': 'work-agent.assets/v1',
            'updated_at': '2026-10-22',
            'observation_ttl_hours': 24,
            'coverage': {'in_scope_domains': ['home', 'cloud'],
                         'out_of_scope_domains': ['work_lab']},
            'assets': assets if assets is not None else ASSETS,
        }
        self.write('config/assets.json', json.dumps(data, ensure_ascii=False))

    def write_pool(self, extra=None, nodes=None):
        bots = [{'ip': '192.168.77.%d' % (20 + i), 'hostname': 'bot-%02d' % i,
                 'type': 'bot', 'role': 'idle'} for i in range(1, 6)]
        bots += list(extra or [])
        self.write('scripts/ops_engine/config/ops_config.json',
                   json.dumps({'bots_fleet': bots, 'nodes': list(nodes or [])},
                              ensure_ascii=False))

    def audit(self, **kw):
        kw.setdefault('root', str(self.repo))
        kw.setdefault('omostation_dir', str(self.omo))
        kw.setdefault('local_ops_dir', str(self.lops))
        kw.setdefault('omlxcd_config', str(self.omlxcd))
        return PROBE.audit(**kw)

    def run_cli(self, argv):
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf_out), \
                contextlib.redirect_stderr(buf_err):
            rc = PROBE.main(['--root', str(self.repo),
                             '--omostation-dir', str(self.omo),
                             '--local-ops-dir', str(self.lops),
                             '--omlxcd-config', str(self.omlxcd)]
                            + list(argv))
        return rc, buf_out.getvalue(), buf_err.getvalue()


# ── 授权守卫（不变量 ①） ───────────────────────────────────────────

class TestAuthorisationGuard(Fixture):
    def test_unauthorised_assets_are_not_allowed(self):
        allowed, denied = PROBE.authorised_assets(
            ASSETS, ['home', 'cloud'])
        self.assertEqual({a['asset_id'] for a in allowed}, {'mini', 'mbp'})
        self.assertEqual({a['asset_id'] for a in denied},
                         {'y7000p', 'um870', 'um870-vm101',
                          'intel-mini-01'})

    def test_out_of_scope_domain_is_denied(self):
        allowed, denied = PROBE.authorised_assets(ASSETS, ['home', 'cloud'])
        um870 = [d for d in denied if d['asset_id'] == 'um870'][0]
        self.assertIn('范围', um870['reason'])

    def test_skip_pending_authorization_is_denied(self):
        _allowed, denied = PROBE.authorised_assets(ASSETS, ['home', 'cloud'])
        y = [d for d in denied if d['asset_id'] == 'y7000p'][0]
        self.assertIn('未授权', y['reason'])

    def test_denied_assets_are_never_probed(self):
        """未授权的**一个都不碰** —— 连别名都不该被 ssh。"""
        probed = []

        def fake(alias, timeout=8):
            probed.append(alias)
            return {'state': 'REACHABLE', 'detail': None}
        original = PROBE.probe_ssh
        PROBE.probe_ssh = fake
        self.addCleanup(lambda: setattr(PROBE, 'probe_ssh', original))
        data = self.audit(probe_usability_flag=True)
        self.assertNotIn('y7000p', probed)
        self.assertNotIn('um870', probed)
        self.assertEqual(data['summary']['allowed_to_probe'], 2)
        self.assertEqual(data['summary']['denied_not_probed'], 4)

    def test_out_of_scope_domain_beats_authorized_policy(self):
        """**域外即使写着「已授权」也不许探** —— 域的边界优先。"""
        allowed, denied = PROBE.authorised_assets(ASSETS, ['home', 'cloud'])
        self.assertNotIn('um870-vm101', {a['asset_id'] for a in allowed})
        self.assertIn('um870-vm101', {d['asset_id'] for d in denied})

    def test_probe_self_check_reports_no_violation(self):
        original = PROBE.probe_ssh
        PROBE.probe_ssh = lambda alias, timeout=8: {
            'state': 'REACHABLE', 'detail': None}
        self.addCleanup(lambda: setattr(PROBE, 'probe_ssh', original))
        data = self.audit(probe_usability_flag=True)
        self.assertEqual(data['unauthorised_probes'], [])
        self.assertEqual(data['summary']['unauthorised_probes'], 0)

    def test_probe_self_check_blocks_exit_3(self):
        """万一混进未授权资产 ⇒ 退出码 3（安全门禁）。"""
        original = PROBE.probe_usability
        PROBE.probe_usability = lambda allowed: (
            [{'asset_id': 'y7000p', 'alias': 'y7000p', 'state': 'REACHABLE',
              'detail': None}], ['y7000p'])
        self.addCleanup(lambda: setattr(PROBE, 'probe_usability', original))
        rc, _o, err = self.run_cli(['--probe-usability'])
        self.assertEqual(rc, 3)
        self.assertIn('未授权', err)

    def test_local_asset_needs_no_alias(self):
        original = PROBE.probe_ssh
        PROBE.probe_ssh = lambda alias, timeout=8: {
            'state': 'REACHABLE', 'detail': None}
        self.addCleanup(lambda: setattr(PROBE, 'probe_ssh', original))
        data = self.audit(probe_usability_flag=True)
        by = {u['asset_id']: u for u in data['usability']}
        self.assertEqual(by['mini']['state'], 'LOCAL')
        self.assertIsNone(by['mini']['alias'])


# ── 读不到 ≠ 0 ─────────────────────────────────────────────────────

class TestUnreadableIsNotZero(Fixture):
    @requires_yaml
    def test_missing_registry_reports_none_count(self):
        data = self.audit(omostation_dir=str(self.missing),
                          local_ops_dir=str(self.missing),
                          omlxcd_config=str(self.missing))
        rec = data['registries']['omostation_nodes']
        self.assertEqual(rec['state'], 'UNREADABLE')
        self.assertIsNone(rec['count'])
        self.assertIsNone(data['registries']['local-ops_services']['count'])

    def test_missing_assets_file_is_error_not_empty(self):
        os.remove(self.repo / 'config' / 'assets.json')
        data = self.audit()
        self.assertEqual(data['registries']['work-agent_assets']['state'],
                         'UNREADABLE')
        self.assertIsNone(data['registries']['work-agent_assets']['count'])

    def test_broken_assets_json_is_read_error(self):
        self.write('config/assets.json', '{not json')
        data = self.audit()
        self.assertEqual(data['registries']['work-agent_assets']['state'],
                         'READ_ERROR')

    def test_no_pyyaml_is_not_zero(self):
        """⚠⚠⚠ **§5.53：这条断言原来不存在** ——
        「**缺 PyYAML ⇒ 读不到，不是 0 条**」这条 doctrine
        **只在 `UNREADABLE` 那条路径上被测过**，
        **`NO_PYYAML` 这条路径没人测** ⇒ 把它折算成 0 也不会有人发现。
        ⇒ ⇒ **显式把 yaml 拿掉**（猴补 `_yaml`）⇒ 断的是「**读不到**」这一支。

        ⚠ **不依赖本机装没装 PyYAML** ⇒ 夹具猴补 ⇒ **在每台机器上都成立**。
        """
        original = PROBE._yaml
        PROBE._yaml = lambda: None
        self.addCleanup(lambda: setattr(PROBE, '_yaml', original))
        rec = PROBE.load_yaml_registry('/nonexistent/nodes.yaml', 'nodes')
        self.assertEqual(rec['state'], 'NO_PYYAML')
        self.assertIsNone(rec['count'],
                          '⚠⚠ **读不到 ≠ 0** —— 缺依赖时 count 必须是 None')
        self.assertEqual(rec['items'], [])

    @requires_yaml
    def test_broken_yaml_is_read_error(self):
        (self.omo / 'nodes.yaml').write_text('a: [unclosed', encoding='utf-8')
        data = self.audit()
        self.assertEqual(data['registries']['omostation_nodes']['state'],
                         'READ_ERROR')


# ── 矛盾 vs 缺口 ───────────────────────────────────────────────────

class TestDriftVsGap(Fixture):
    def test_ttl_expiry_is_a_gap_not_drift(self):
        data = self.audit()
        self.assertEqual(data['summary']['registry_drift'], 0)
        kinds = [g['kind'] for g in data['registry_gaps']]
        self.assertIn('ttl_expiry', kinds)

    def test_reachable_but_no_actions_is_a_gap(self):
        data = self.audit()
        kinds = [g['kind'] for g in data['registry_gaps']]
        self.assertIn('reachable_but_no_actions', kinds)
        self.assertEqual(data['summary']['registry_drift'], 0)

    def test_duplicate_asset_id_is_drift(self):
        dup = ASSETS + [dict(ASSETS[0])]
        self.write_assets(dup)
        data = self.audit()
        self.assertTrue(any(d['kind'] == 'duplicate_asset_id'
                            for d in data['registry_drift']))

    def test_authorised_but_no_actions_is_drift(self):
        broken = [dict(a) for a in ASSETS]
        broken[0]['allowed_actions'] = []
        self.write_assets(broken)
        data = self.audit()
        self.assertTrue(any(d['kind'] == 'authorised_but_no_actions'
                            for d in data['registry_drift']))

    def test_drift_gate_returns_2(self):
        broken = [dict(a) for a in ASSETS]
        broken[0]['allowed_actions'] = []
        self.write_assets(broken)
        rc, _o, err = self.run_cli(['--fail-on-registry-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('声明漂移', err)

    def test_drift_gate_is_quiet_when_clean(self):
        rc, _o, _e = self.run_cli(['--fail-on-registry-drift'])
        self.assertEqual(rc, 0)


# ── 同族与差集 ─────────────────────────────────────────────────────

class TestIdentityAndCoverage(Fixture):
    def test_bot_and_intel_mini_are_one_family(self):
        """`bot-01` 与 `intel-mini-01` 是**同一族**（编号一一对应）。"""
        self.assertEqual(PROBE.family_key('intel-mini-01'), 'bot-01')
        self.assertEqual(PROBE.family_key('bot-01'), 'bot-01')

    def test_unrelated_names_are_not_families(self):
        self.assertNotEqual(PROBE.family_key('mini'), PROBE.family_key('mbp'))

    def test_families_are_reported(self):
        data = self.audit()
        fams = data['identity']['families']
        self.assertIn('bot-01', fams)
        self.assertIn('intel-mini-01', fams['bot-01'])
        # ⚠⚠⚠ **§5.53：这一条是「变异打不中」逼出来的** ——
        # 原来只断言 `assertIn` ⇒ 把「只出现一次的名字」也算成「族」**照样绿**
        # ⇒ **「同族倍数」这条判据根本没被钉住**。
        # ⇒ ⇒ **单例族不许进 `families`**（族＝**同一种写法的多个别名**）。
        self.assertNotIn('mini', fams,
                         '⚠⚠ 只出现一次的名字不是「族」⇒ 不该进 families')
        for key, names in fams.items():
            self.assertGreaterEqual(len(names), 2,
                                    '⚠⚠ 族 %s 只有 %d 个别名 ⇒ 不是族'
                                    % (key, len(names)))

    @requires_yaml
    def test_verbatim_shared_is_reported(self):
        data = self.audit()
        self.assertIn('y7000p', data['identity']['verbatim_shared'])

    def test_only_here_gap_is_reported(self):
        data = self.audit()
        gaps = data['coverage_gaps']['work-agent_assets']['only_here']
        self.assertIn('mini', gaps)

    def test_coverage_gap_gate_returns_4(self):
        rc, _o, err = self.run_cli(['--fail-on-coverage-gap'])
        self.assertEqual(rc, 4)
        self.assertIn('覆盖差集', err)

    def test_pool_capacity_counts_only_worker_type(self):
        """⚠ **执行池**＝ `type == 'bot'` 的那些 ⇒ 基础设施机不占派工容量。"""
        self.write_pool(extra=[{'ip': '192.168.77.25', 'hostname': 'pbs-05',
                                'type': 'infra', 'role': 'pbs'}])
        pool = PROBE.load_authorized_pool(str(self.repo))
        self.assertEqual(pool['count'], 5)
        self.assertNotIn('pbs-05', [b.get('hostname') for b in pool['bots']])

    def test_pool_known_covers_nodes_and_fleet(self):
        """⚠ 「这份权威文件认识的机器」＝ `nodes` ＋ `bots_fleet`（两视图分开）。"""
        self.write_pool(nodes=[{'ip': '192.168.77.25', 'hostname': 'pbs-05',
                                'type': 'infra', 'role': 'pbs'}])
        pool = PROBE.load_authorized_pool(str(self.repo))
        names = [b.get('hostname') for b in pool['known']]
        self.assertIn('pbs-05', names)
        self.assertIn('bot-01', names)

    def test_a_machine_moved_out_of_the_fleet_is_not_a_false_gap(self):
        """⚠ 机器被移出**执行池**（成了基础设施机）⇒ **不能**因此变成
        「别处没人知道它」的假差集 —— 权威文件仍然认识它。"""
        extra_asset = {'asset_id': 'pbs-05', 'kind': 'physical',
                       'domain': 'work_lab', 'ssh_alias': None,
                       'reachability': 'UNKNOWN',
                       'collection_policy': 'skip_pending_authorization',
                       'allowed_actions': [], 'observed_specs': {},
                       'observed_at': None, 'control': 'UNKNOWN',
                       'billing': 'UNKNOWN', 'backup': 'UNKNOWN'}
        self.write_assets(assets=list(ASSETS) + [extra_asset])
        self.write_pool(nodes=[{'ip': '192.168.77.25', 'hostname': 'pbs-05',
                                'type': 'infra', 'role': 'pbs'}])
        data = self.audit()
        gaps = data['coverage_gaps']['work-agent_assets']['only_here']
        self.assertNotIn('pbs-05', gaps)

    def test_normalise_strips_prefix_and_domain(self):
        self.assertEqual(PROBE.normalise('engine-omlx-local'),
                         'omlx-local')
        self.assertEqual(PROBE.normalise('macmini.local'), 'macmini')
        self.assertEqual(PROBE.normalise('NODE-MACMINI'), 'macmini')


# ── 声明处解析 ─────────────────────────────────────────────────────

class TestRegistryParsing(Fixture):
    @requires_yaml
    def test_multi_document_yaml_is_parsed(self):
        rec = PROBE.load_yaml_registry(str(self.omo / 'nodes.yaml'), 'nodes')
        self.assertEqual(rec['state'], 'READ')
        self.assertEqual(rec['count'], 3)
        self.assertEqual(rec['documents'], 2)

    @requires_yaml
    def test_engines_node_ref_is_used_as_name(self):
        rec = PROBE.load_yaml_registry(str(self.omo / 'engines.yaml'), 'engines')
        self.assertEqual({e['node_ref'] for e in rec['items']},
                         {'local-mac', 'macmini'})

    @requires_yaml
    def test_local_ops_nodes_are_read(self):
        rec = PROBE.load_local_ops_services(str(self.lops / 'services.yaml'))
        self.assertEqual(rec['state'], 'READ')
        self.assertEqual(sorted(rec['nodes']), ['macmini', 'mbp', 'y7000p'])

    @requires_tomllib
    def test_omlxcd_backends_are_read(self):
        rec = PROBE.load_omlx_backends(str(self.omlxcd))
        self.assertEqual(rec['state'], 'READ')
        self.assertEqual(rec['count'], 1)

    def test_assets_health_counts(self):
        h = PROBE.assets_health(ASSETS)
        self.assertEqual(h['total'], 6)
        self.assertEqual(h['specs_empty'], 3)
        self.assertEqual(h['observed_at_null'], 3)
        self.assertEqual(h['control_unknown'], 6)

    def test_authorisation_counts(self):
        data = self.audit()
        self.assertEqual(data['summary']['allowed_to_probe'], 2)
        self.assertEqual(data['summary']['denied_not_probed'], 4)


# ── 解释器下限：自己选带 tomllib 的（§5.60）────────────────────────
#
# ⚠⚠⚠ **为什么这一组测试存在**（§5.60 实测）：
#   `model_gateway_probe` 早在 §5.52 就有 `pick_local_python()`，
#   **本探针没有** ⇒ **同一个病在第二个探针上复发**：
#   MBP 的**系统 `python3` 是 3.9**（无 `tomllib`）⇒ 用它跑本探针 ⇒
#   **omlxc 后端表整层读不到**（`NO_TOMLLIB`）⇒ 而**探针自己不会红**
#   ⇒ **静默降级** ⇒ 「读不到」被当成了「没有」
#   ⇒ **能力表从 6 处塌成 5 处**，差集也少报 3 台机器。
#   ⚠ 实测：MBP 上用 3.9 ⇒ `NO_TOMLLIB`/count=None；
#     同一台机器用 3.13 ⇒ **READ/6**，差集 **19 → 22**。
#   ⇒ **两机读数不同，不是数据不同，是尺子不同。**
#
# ⚠ **断言不许依赖「这台机器恰好在跑什么」**（§5.52 纪律）⇒
#   候选清单与「有没有 tomllib」**都能注入** ⇒ 单测不依赖本机装了什么。


class TestReexecNeverReplacesTheCaller(unittest.TestCase):
    """⚠⚠⚠ **「重启自己」只许发生在脚本入口**（§5.68 实测踩到）。

    ⚠⚠⚠ **病**：`_needs_full_reader_reexec` 用 `os.execve` ⇒ **它替换整个进程映像**。
    ⇒ 有人在**进程内**调 `main()`（**合同测试就是**），
    而当前解释器又**没有 `tomllib`**（MBP 的系统 `python3` 是 **3.9**）
    ⇒ ⇒ **调用方的进程被直接换掉**
    ⇒ **它后面的代码一行都不执行**，**退出码变成探针的退出码**（常常是 **0**）
    ⇒ ⇒ **测试套件「跑完了」却一行 summary 都没有**
    ⇒ **静默零比红更危险** —— 它看起来是绿的。

    ⚠ **断言不许依赖「这台机器恰好在跑什么」**（§5.52 纪律）⇒
    「要不要重启」与「换进程」**都注入** ⇒ 本机有没有 `tomllib` 都不影响。
    """

    def _patched(self, argv0, should_reexec=True):
        """把 `sys.argv[0]` 摆成 `argv0`，并把「换进程」换成**探针**。"""
        import unittest.mock as _m
        old_argv = list(sys.argv)
        self.addCleanup(lambda: sys.__setattr__('argv', old_argv))
        sys.argv = [argv0] + old_argv[1:]
        spy = _m.Mock(side_effect=OSError('blocked by contract test'))
        p1 = _m.patch.object(PROBE, '_should_reexec',
                             return_value=should_reexec)
        p2 = _m.patch.object(PROBE.os, 'execve', spy)
        p1.start()
        p2.start()
        self.addCleanup(p1.stop)
        self.addCleanup(p2.stop)
        return spy

    def test_in_process_call_never_replaces_the_caller_process(self):
        """⚠⚠⚠ **进程内调用 ⇒ 绝不换掉调用方**（哪怕它「该重启」）。

        ⇒ 这条是**静默零**的唯一防线：
        破了它，**套件会静默退出 0、一行 summary 都没有**。

        ⚠⚠⚠ **判据必须落在「换进程有没有被调用」上**（§5.68 变异验证实测）：
        只断言「返回值是 False」**打不中真正的变异** ——
        因为 `os.execve` 失败时也返回 False ⇒ **「闸拒绝了」与「换失败了」不可分**
        ⇒ ⇒ 那是一条**等价变异**（打不中不算数）。
        """
        spy = self._patched('/some/other/program.py', should_reexec=True)
        self.assertFalse(PROBE._needs_full_reader_reexec([]))
        self.assertEqual(spy.call_count, 0,
                         '⚠⚠⚠ 进程内调用**不许**换掉调用方的进程'
                         '（`os.execve` 一旦发生 ⇒ 调用方后面的代码全不执行）')

    def test_script_entrypoint_still_reexecs(self):
        """⚠ **脚本入口时「重启自己」必须照旧发生** —— 那是 §5.60 的本意。

        ⇒ 这条钉住「修复没有把 §5.60 的能力一起关掉」。
        """
        probe = str(ROOT / 'scripts' / 'compute_capability_probe.py')
        spy = self._patched(probe, should_reexec=True)
        try:
            PROBE._needs_full_reader_reexec([])
        except OSError:
            pass                       # 探针的 execve 被我挡住 ⇒ 正常
        self.assertEqual(spy.call_count, 1,
                         '脚本入口时**必须**仍然重启自己（§5.60 的尺子同源）')

    def test_entrypoint_detection_is_true_for_the_probe_script(self):
        """入口判定：argv[0] 就是这个脚本 ⇒ **是入口**。"""
        probe = str(ROOT / 'scripts' / 'compute_capability_probe.py')
        old = sys.argv
        self.addCleanup(lambda: sys.__setattr__('argv', old))
        sys.argv = [probe]
        self.assertTrue(PROBE._is_script_entrypoint())

    def test_entrypoint_detection_is_false_for_another_program(self):
        """入口判定：argv[0] 是别的程序 ⇒ **不是入口**。"""
        old = sys.argv
        self.addCleanup(lambda: sys.__setattr__('argv', old))
        sys.argv = ['/usr/bin/python3', '-m', 'unittest']
        self.assertFalse(PROBE._is_script_entrypoint())

    def test_entrypoint_detection_is_false_when_argv_is_empty(self):
        """入口判定：`sys.argv` 为空（嵌入式解释器）⇒ **不是入口**。"""
        old = sys.argv
        self.addCleanup(lambda: sys.__setattr__('argv', old))
        sys.argv = []
        self.assertFalse(PROBE._is_script_entrypoint())

    def test_main_returns_to_its_caller_in_process(self):
        """⚠⚠⚠ **端到端**：`main()` 进程内被调用 ⇒ **调用方还活着**。

        ⇒ 这条直接对应实测症状：
        「`MARKER-AFTER` 永远不打印」⇒ 进程被换掉 ⇒ 套件静默退出 0。

        ⚠⚠⚠ **判据同样落在「换进程有没有被调用」上** ——
        只断言「`main()` 返回了整数」**打不中真正的变异**
        （`os.execve` 被 mock 挡住时它**照样返回**）⇒ 那也是等价变异。
        """
        import unittest.mock as _m
        old = sys.argv
        self.addCleanup(lambda: sys.__setattr__('argv', old))
        sys.argv = ['/usr/bin/python3', '-m', 'unittest']
        spy = _m.Mock(side_effect=OSError('must not be called'))
        with _m.patch.object(PROBE, '_should_reexec', return_value=True), \
                _m.patch.object(PROBE.os, 'execve', spy):
            rc = PROBE.main(['--root', str(ROOT)])
        self.assertIsInstance(rc, int)
        self.assertEqual(spy.call_count, 0,
                         '⚠⚠⚠ `main()` 进程内被调用 ⇒ **绝不许**换掉调用方')


class TestInterpreterSelection(unittest.TestCase):
    """**尺子**必须先定，再量。"""

    def _fake_interp(self, tmp, name='python3.12'):
        """造一个**真的存在于磁盘上**的解释器路径（不依赖本机装了什么）。

        ⚠ 与 `model_gateway_probe` 的既有约定一致：**候选必须真的在磁盘上**
        ⇒ 不许拿不存在的路径去跑。
        """
        path = os.path.join(tmp, name)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('#!/bin/sh\n')
        return path

    def test_picks_a_candidate_that_has_tomllib(self):
        """候选里有一个带 tomllib ⇒ 就选它。

        ⚠⚠⚥ **§5.100：现在要求【两个依赖都齐】** ⇒ ⇒ ⚠ **本测试必须同时注入
        PyYAML 判定**（⚠ **§5.52 纪律：断言不许依赖「这台机器恰好装没装」））。
        """
        with tempfile.TemporaryDirectory() as tmp:
            fake = self._fake_interp(tmp)
            chosen = PROBE.pick_local_python(
                candidates=[fake], has_tomllib=lambda p: p == fake,
                has_pyyaml=lambda p: p == fake)
            self.assertEqual(chosen, fake)

    def test_falls_back_to_sys_executable_when_none_has_tomllib(self):
        """一个都没有 ⇒ 退回 `sys.executable`（**不是报错**）。

        ⚠ 退回后仍是**明确的 `NO_TOMLLIB` 不可判**，
        而不是把探针整段打挂 —— 这是 §5.52 立的口径。
        """
        chosen = PROBE.pick_local_python(
            candidates=['/nonexistent/a'],
            has_tomllib=lambda p: False,
            has_pyyaml=lambda p: False)
        self.assertEqual(chosen, sys.executable)

    def test_current_interpreter_is_preferred_when_it_has_tomllib(self):
        """当前解释器自己有 ⇒ **不换**（不白白重启一次）。"""
        chosen = PROBE.pick_local_python(
            candidates=[], has_tomllib=lambda p: True,
            has_pyyaml=lambda p: True)
        self.assertEqual(chosen, sys.executable)

    def test_candidate_must_exist_on_disk(self):
        """⚠ **列出来的候选还得真的在**（不许拿不存在的路径去跑）。"""
        ghost = '/nonexistent/bin/python3.12'
        chosen = PROBE.pick_local_python(
            candidates=[ghost], has_tomllib=lambda p: p == ghost,
            has_pyyaml=lambda p: p == ghost)
        self.assertEqual(chosen, sys.executable)

    def test_candidate_list_is_injectable_and_not_hardcoded_in_tests(self):
        """⚠ **候选清单可注入** ⇒ 单测不依赖本机装了什么（§5.52）。"""
        self.assertTrue(callable(PROBE.pick_local_python))
        self.assertIsInstance(PROBE.TOML_PYTHON_CANDIDATES, tuple)
        for cand in PROBE.TOML_PYTHON_CANDIDATES:
            self.assertTrue(cand.startswith('/'), '候选应是绝对路径: %r' % cand)

    def test_candidate_list_matches_the_gateway_probe(self):
        """⚠⚠⚠ **同一把尺子** —— 两个探针的候选清单**必须一致**。

        ⚠ **为什么**（§5.60）：`model_gateway_probe`（§5.52）与本探针（§5.60）
        **都要选带 `tomllib` 的解释器** ⇒ 它们是**同一个尺子的两把尺**。
        ⇒ 清单一旦漂移 ⇒ 一台机器上两个探针用**不同版本**的判据
        ⇒ **两机读数不同**的那个洞又开了。
        ⚠ 这条断言是**机器无关**的 ⇒ 变异 V83（清空候选）打不中它 ⇒ **必须能打中**。
        """
        spec = importlib.util.spec_from_file_location(
            'model_gateway_probe_for_contract',
            ROOT / 'scripts' / 'model_gateway_probe.py')
        gateway = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gateway)
        self.assertEqual(
            list(PROBE.TOML_PYTHON_CANDIDATES),
            list(gateway.LOCAL_PYTHON_CANDIDATES),
            '⚠ 两个探针的候选清单漂移了 ⇒ **尺子不再同源**')

    def test_candidate_list_contains_a_real_interpreter(self):
        """⚠ **清单里至少有一条**在这台机器上**真的存在**且**带 tomllib**。

        ⇒ 否则「选择器」永远选不到东西 ⇒ 静默退回 `sys.executable`
        ⇒ 在 3.9 上就是**整层读不到** ⇒ **又一处静默降级**。
        ⚠ **机器无关**的写法：用**注入的** `has_tomllib` 判定候选**路径形态**，
        再用**真实的** `_has_tomllib` 判定**候选内容**。
        """
        real = [c for c in PROBE.TOML_PYTHON_CANDIDATES
                if os.path.exists(c) and PROBE._has_tomllib(c)]
        if not real:
            self.skipTest('本机没有任何候选解释器带 tomllib ⇒ 这条不可测')
        # ⚠ 真实的 `_has_tomllib` 必须认这些候选 ⇒ 选择器**选得出**
        chosen = PROBE.pick_local_python()
        self.assertTrue(PROBE._has_tomllib(chosen),
                        '选出的解释器 %r 必须真的能 import tomllib' % chosen)

    def test_reexec_is_not_triggered_when_tomllib_is_available(self):
        """本解释器有 tomllib ⇒ **一次都不重启**（CI 上不该发生）。"""
        if not HAVE_TOMLLIB:
            self.skipTest('本解释器无 tomllib ⇒ 这条路径本机不可测')
        self.assertFalse(PROBE._needs_full_reader_reexec([]))

    def test_reexec_sentinel_prevents_restart_loop(self):
        """⚠ **哨兵防环**：已经重启过一次 ⇒ 不再重启。

        ⇒ 否则「选出的解释器仍无 tomllib」会**无限重启**。
        """
        old = os.environ.get(PROBE.REEXEC_SENTINEL)
        os.environ[PROBE.REEXEC_SENTINEL] = '1'
        try:
            # 即使本机没有 tomllib，哨兵在 ⇒ 也**不得**再重启
            self.assertFalse(PROBE._needs_full_reader_reexec([]))
        finally:
            if old is None:
                os.environ.pop(PROBE.REEXEC_SENTINEL, None)
            else:
                os.environ[PROBE.REEXEC_SENTINEL] = old

    def test_no_tomllib_and_unreadable_are_different_states(self):
        """⚠⚠ **`NO_TOMLLIB` ≠ `UNREADABLE`** —— 尺子问题 ≠ 数据问题。

        ⇒ 两者混为一谈 ⇒ 「读不到」被当成「没有」⇒ 静默降级。

        ⚠⚠ **断言必须机器无关**（§5.52 纪律）：本机解释器有没有 `tomllib`
        **会改变这条测试走哪条分支** ⇒ **不能**直接断言本机的返回值。
        ⇒ **两条分支都要能断言**：
          * 本机**有** `tomllib` ⇒ 文件读不到 ⇒ `UNREADABLE`
          * 本机**没有** `tomllib` ⇒ ⇒ `NO_TOMLLIB`（**尺子问题**）
        ⇒ **用子解释器**（强行屏蔽 `tomllib`）去测**另一条分支** ⇒
        **两种机器上都是同一个判定**。
        """
        rec = PROBE.load_omlx_backends('/definitely/not/here.toml')
        if HAVE_TOMLLIB:
            self.assertEqual(rec['state'], 'UNREADABLE')
        else:
            self.assertEqual(rec['state'], 'NO_TOMLLIB',
                             '本机没有 tomllib ⇒ 必须是 NO_TOMLLIB（尺子问题）')
        self.assertIsNone(rec['count'])
        self.assertNotEqual(rec['state'], 'NO_TOMLLIB' if HAVE_TOMLLIB
                            else 'UNREADABLE')

    def test_no_tomllib_state_is_reachable_and_distinct(self):
        """⚠⚠ **「没有 tomllib」这条状态必须真的存在，且与 UNREADABLE 分开**。

        ⇒ 用**子解释器**跑一个「假装没有 tomllib」的环境 ⇒
        探针必须报 `NO_TOMLLIB`（**尺子问题**），**不是** `UNREADABLE`（**数据问题**）。
        ⚠ 变异 V86（把 NO_TOMLLIB 改成 UNREADABLE）就是靠这条抓住的。
        """
        probe = str(ROOT / 'scripts' / 'compute_capability_probe.py')
        missing = '/definitely/not/here.toml'
        script = '\n'.join([
            'import sys, runpy',
            # 让 `import tomllib` 失败 —— 模拟 3.9 那个解释器
            "sys.modules['tomllib'] = None",
            'sys.argv = ["compute_capability_probe.py", "--json", '
            '"--omlxcd-config", %s]' % json.dumps(missing),
            'runpy.run_path(%s, run_name="__main__")' % json.dumps(probe),
        ])
        env = dict(os.environ)
        # ⚠ 哨兵在 ⇒ **不许重启**（否则会跳到真有 tomllib 的解释器去）
        env[PROBE.REEXEC_SENTINEL] = '1'
        proc = _br.run_compat([sys.executable, '-B', '-c', script],
                              capture_output=True, text=True, timeout=120,
                              env=env)
        self.assertEqual(proc.returncode, 0,
                         '探针应当正常跑完并报不可判：%s' % proc.stderr[:300])
        # ⚠ `--json` 输出是**多行** JSON ⇒ 整体解析（不是取最后一行）
        data = json.loads(proc.stdout)
        state = data['registries']['omlxcd_backends']['state']
        self.assertEqual(state, 'NO_TOMLLIB',
                         '缺 tomllib 时必须报 NO_TOMLLIB（尺子问题），实际 %r'
                         % state)
        self.assertIsNone(data['registries']['omlxcd_backends']['count'])

    def test_should_reexec_is_false_when_tomllib_is_available(self):
        """⚠ **有 tomllib ⇒ 一次都不重启**（CI 上不该发生）。"""
        self.assertFalse(PROBE._should_reexec(has_tomllib=True,
                                                has_pyyaml=True,
                                                sentinel_set=False,
                                                interp='/opt/homebrew/bin/python3',
                                                current='/usr/bin/python3'))

    def test_should_reexec_is_false_when_sentinel_is_set(self):
        """⚠ **哨兵在 ⇒ 不再重启**（防无限重启）。

        ⚠ 变异 V84（哨兵失效）就是靠这条抓住的。
        """
        self.assertFalse(PROBE._should_reexec(has_tomllib=False,
                                                has_pyyaml=False,
                                                sentinel_set=True,
                                                interp='/opt/homebrew/bin/python3',
                                                current='/usr/bin/python3'))

    def test_should_reexec_is_true_without_tomllib_and_without_sentinel(self):
        """⚠ **缺 tomllib ＋ 没重启过 ⇒ 该重启**（这才是 MBP 的情况）。"""
        self.assertTrue(PROBE._should_reexec(has_tomllib=False,
                                               has_pyyaml=False,
                                               sentinel_set=False,
                                               interp='/opt/homebrew/bin/python3',
                                               current='/usr/bin/python3'))

    def test_should_reexec_is_false_when_no_other_interpreter_exists(self):
        """⚠ **找不到别的解释器 ⇒ 不重启**（保持 `NO_TOMLLIB` 不可判）。

        ⇒ 宁可**明确不可判**，也不要**重启到同一个没 tomllib 的解释器**。
        """
        self.assertFalse(PROBE._should_reexec(has_tomllib=False,
                                                has_pyyaml=False,
                                                sentinel_set=False,
                                                interp='/usr/bin/python3',
                                                current='/usr/bin/python3'))

    def test_probe_source_declares_the_toml_floor(self):
        """⚠ 源码里必须**留着**这条纪律的说明 —— 否则后人会把它删掉。"""
        src = (ROOT / 'scripts' / 'compute_capability_probe.py').read_text(
            encoding='utf-8')
        self.assertIn('pick_local_python', src)
        self.assertIn('REEXEC_SENTINEL', src)

    def test_sentinel_name_is_a_literal_cross_process_contract(self):
        """⚠⚠⚠ **哨兵的名字是跨进程契约** —— 必须用**字面量**钉住。

        ⇒ ⚠ **为什么不能用符号引用来测**：
        测试里写 `PROBE.REEXEC_SENTINEL` ⇒ **改名后测试也跟着改**
        ⇒ 变异（把名字打错）**永远抓不住**。
        ⇒ 而这个名字要跨**进程**传（父进程设、子进程读）⇒
        **它是一个对外契约**，不是实现细节。

        ⚠ **打错的后果**：子进程**认不出哨兵** ⇒ **再重启一次**
        ⇒ **无限重启**（§5.60 修的正是这个）。
        """
        self.assertEqual(PROBE.REEXEC_SENTINEL,
                         'WORK_AGENT_COMPUTE_PROBE_REEXEC',
                         '⚠⚠ 哨兵名是**跨进程契约** ⇒ 改名 = 契约破坏 '
                         '⇒ 子进程认不出 ⇒ 无限重启')

    def test_sentinel_name_is_actually_read_from_the_environment(self):
        """⚠ 源码必须真的**从环境变量**读哨兵（不是从别处）。"""
        src = (ROOT / 'scripts' / 'compute_capability_probe.py').read_text(
            encoding='utf-8')
        self.assertIn('os.environ.get(REEXEC_SENTINEL)', src)
        self.assertIn("env[REEXEC_SENTINEL] = '1'", src)

    def test_reexec_target_is_the_probe_script_itself(self):
        """⚠ **重启的目标必须是本探针自己** —— 不是某个别的脚本。

        ⇒ 否则「重启」会跑到别的东西上 ⇒ 读数口径完全变了。
        """
        src = (ROOT / 'scripts' / 'compute_capability_probe.py').read_text(
            encoding='utf-8')
        self.assertIn("script = os.path.abspath(__file__)", src)
        self.assertIn('os.execve(interp, [interp, \'-B\', script] + argv, env)',
                      src)


# ── 只读性 ─────────────────────────────────────────────────────────

class TestReadOnly(Fixture):
    def test_default_opens_no_socket(self):
        def boom(*a, **k):
            raise AssertionError('默认不许发网络请求')
        original = socket.socket
        socket.socket = boom
        self.addCleanup(lambda: setattr(socket, 'socket', original))
        self.audit()

    def test_default_runs_no_subprocess(self):
        def boom(*a, **k):
            raise AssertionError('默认不许起子进程')
        original = PROBE._br.run_bounded
        PROBE._br.run_bounded = boom
        self.addCleanup(lambda: setattr(PROBE._br, 'run_bounded', original))
        self.audit()

    def test_probe_writes_no_file(self):
        before = {p: p.read_bytes() for p in self.repo.rglob('*')
                  if p.is_file()}
        self.audit()
        after = {p: p.read_bytes() for p in self.repo.rglob('*')
                 if p.is_file()}
        self.assertEqual(before, after)

    def test_ssh_probe_runs_only_true(self):
        """远端**只跑 `true`** —— 不读数据、不改状态。"""
        captured = {}
        original = PROBE._br.run_bounded

        def fake(cmd, **kw):
            captured['cmd'] = list(cmd)
            return {'status': 'OK', 'stdout': '', 'stderr': '',
                    'returncode': 0, 'ran': True}
        PROBE._br.run_bounded = fake
        self.addCleanup(lambda: setattr(PROBE._br, 'run_bounded', original))
        PROBE.probe_ssh('mbp')
        self.assertEqual(captured['cmd'][-1], 'true')
        self.assertIn('BatchMode=yes', captured['cmd'])


# ── 输出 ───────────────────────────────────────────────────────────

class TestOutput(Fixture):
    def test_json_is_machine_readable(self):
        rc, out, _e = self.run_cli(['--json'])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertIn('summary', data)
        self.assertIn('identity', data)

    def test_render_shows_registries(self):
        data = self.audit()
        text = PROBE.render(data)
        self.assertIn('work-agent_assets', text)
        self.assertIn('ops_config_bots', text)

    def test_render_shows_authorisation(self):
        data = self.audit()
        text = PROBE.render(data)
        self.assertIn('登记 ≠ 采集授权', text)

    def test_render_says_usability_unmeasured(self):
        data = self.audit()
        text = PROBE.render(data)
        self.assertIn('未测连通性', text)



class TestMachineAnchors(unittest.TestCase):
    """机器锚点覆盖（§5.40）＋ **逐条**观测新鲜度。

    两条判据：

      * **锚点表读不到 ⇒ 不可判**（不是「一族都没锚定」）
      * **文件级 `updated_at` 会掩盖逐条过期** ⇒ 两层必须分开报
    """

    def test_real_anchor_table_is_readable(self):
        out = PROBE.load_anchor_coverage(str(ROOT))
        self.assertEqual(out['state'], 'READ')
        self.assertGreaterEqual(out['anchored_count'], 11)

    def test_real_unanchored_multi_family_is_zero(self):
        """⚠ 本仓那 5 组「同族」（`intel-mini-0N` / `bot-0N`）**必须**已被锚定。"""
        assets = json.loads((ROOT / 'config' / 'assets.json').read_text(
            encoding='utf-8'))
        ops = json.loads((ROOT / 'scripts' / 'ops_engine' / 'config'
                          / 'ops_config.json').read_text(encoding='utf-8'))
        names = {
            'assets': [a.get('asset_id') for a in assets.get('assets') or []],
            'ops_config': [b.get('hostname') for b in
                           (ops.get('nodes') or []) + (ops.get('bots_fleet') or [])],
        }
        out = PROBE.load_anchor_coverage(str(ROOT), names)
        self.assertEqual(out['unanchored_count'], 0)
        self.assertEqual(sorted(out['unanchored_families']), [])

    def test_unanchored_multi_family_is_detected(self):
        """⚠ 锚点表**没覆盖**的「多写法族」必须被报出来 ——
        不能因为「表在」就当所有族都归一了（§5.40）。"""
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'config' / 'machine-anchors.json'
            p.parent.mkdir(parents=True)
            p.write_text(json.dumps({
                'schema_version': 'work-agent.machine-anchors/v1',
                'anchors': [{'anchor_id': 'bot-01',
                             'asset_id': 'intel-mini-01',
                             'fleet_name': 'bot-01', 'hostname': 'bot-01',
                             'identity': {'kind': 'machine_id',
                                          'value': 'aaaa'}}]}),
                encoding='utf-8')
            names = {'assets': ['intel-mini-01', 'intel-mini-02'],
                     'ops_config': ['bot-01', 'bot-02']}
            out = PROBE.load_anchor_coverage(tmp, names)
        self.assertEqual(out['state'], 'READ')
        self.assertEqual(out['anchored_count'], 1)
        self.assertEqual(out['unanchored_count'], 1)
        self.assertIn('bot-02', out['unanchored_families'])

    def test_anchor_coverage_unreadable_is_unknown(self):
        """⚠ 读不到 ⇒ `UNKNOWN`（**不可判**），不是「一族都没锚定」。"""
        with tempfile.TemporaryDirectory() as tmp:
            out = PROBE.load_anchor_coverage(tmp)
        self.assertEqual(out['state'], 'UNREADABLE')
        self.assertIsNone(out['anchored_count'])
        self.assertIsNone(out['unanchored_count'])

    def test_anchor_coverage_broken_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'config' / 'machine-anchors.json'
            p.parent.mkdir(parents=True)
            p.write_text('{not json', encoding='utf-8')
            out = PROBE.load_anchor_coverage(tmp)
        self.assertEqual(out['state'], 'READ_ERROR')

    def test_anchor_coverage_unknown_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'config' / 'machine-anchors.json'
            p.parent.mkdir(parents=True)
            p.write_text(json.dumps({'schema_version': 'x/v1',
                                     'anchors': []}), encoding='utf-8')
            out = PROBE.load_anchor_coverage(tmp)
        self.assertEqual(out['state'], 'SCHEMA_UNKNOWN')


class TestPerAssetFreshness(unittest.TestCase):
    """**逐条**观测新鲜度（§5.40）—— 文件级 `updated_at` **会掩盖逐条过期**。"""

    def assets(self):
        return [
            {'asset_id': 'a', 'observed_at': '2026-10-20T00:00:00Z'},
            {'asset_id': 'b', 'observed_at': '2026-10-23T00:00:00Z'},
            {'asset_id': 'c', 'observed_at': None},
            {'asset_id': 'd', 'observed_at': '2026-10-19T00:00:00+08:00'},
        ]

    def test_stale_assets_are_counted_per_entry(self):
        now = datetime.datetime(2026, 10, 23, 12, 0, tzinfo=datetime.timezone.utc)
        h = PROBE.assets_health(self.assets(), ttl_hours=24, now=now)
        self.assertEqual(h['observed_at_stale'], 2)
        self.assertEqual(sorted(h['observed_at_stale_assets']), ['a', 'd'])

    def test_missing_observed_at_is_not_stale(self):
        """⚠ **没观测过 ≠ 观测过期** —— 那是另一档（`observed_at_null`）。"""
        now = datetime.datetime(2026, 10, 23, 12, 0, tzinfo=datetime.timezone.utc)
        h = PROBE.assets_health(self.assets(), ttl_hours=24, now=now)
        self.assertNotIn('c', h['observed_at_stale_assets'])
        self.assertEqual(h['observed_at_null'], 1)

    def test_no_ttl_means_no_staleness_judgement(self):
        h = PROBE.assets_health(self.assets())
        self.assertEqual(h['observed_at_stale'], 0)

    def test_real_registry_stale_list_only_has_observed_assets(self):
        assets = json.loads((ROOT / 'config' / 'assets.json').read_text(
            encoding='utf-8'))
        h = PROBE.assets_health(assets.get('assets') or [],
                               ttl_hours=24)
        for asset_id in h['observed_at_stale_assets']:
            entry = next(a for a in assets['assets']
                         if a.get('asset_id') == asset_id)
            self.assertTrue(entry.get('observed_at'),
                            '%s 没有 observed_at 却被判过期' % asset_id)

    def test_real_registry_reports_both_layers(self):
        """⚠ 文件级与逐条**都**要报 —— 只报一层就是掩耳盗铃。"""
        assets = json.loads((ROOT / 'config' / 'assets.json').read_text(
            encoding='utf-8'))
        h = PROBE.assets_health(assets.get('assets') or [],
                               ttl_hours=24)
        self.assertEqual(h['total'], 29)  # 2026-11-06: +unit-studio +ugnas-unit；2026-11-02: +i9-14900
        self.assertGreater(h['observed_at_stale'], 0)


class TestDeclaredSection588(Fixture):
    """⚠⚠⚥⚠▣⚠▣ **§5.88：本探针接上第 14 面**（§5.55：**不新建探针** ⇒ 扩展它）。

    ⚠⚠⚥⚠▣⚠▣ **为什么接** ——
    ⚠ **实测（§5.88 底片逐行复核）：§0.1 的十行里，§4.4 那一行是【唯一一行
    ⚠ 一个声明都没有】的** ⇒ ⇒ ⚠ **而它恰好是腐了的那一行**（「MBP 19 台」）
    ⇒ ⇒ ⚠ **§5.60 早在 10-24 就测出了订正、但 §0.1 从没回填**
    ⇒ ⇒ ⚠ **根因不是「忘了改」，是「改了也没人知道要改」**
    ⇒ ⇒ ✅ **所以它得有自己的白名单** ⇒ ⇒ **§0.1 那一行的数才有人核**
    """

    def test_it_declares_the_capability_metrics(self):
        """⚠ **白名单里必须有 §4.4 那一行的五个数**（且都是可核的路径）。"""
        wm = PROBE.DECLARED_METRICS
        for path in ('compute_capability.declared_assets',
                     'compute_capability.authorised_assets',
                     'compute_capability.unauthorised_assets',
                     'compute_capability.one_place_assets',
                     'compute_capability.coverage_gap_total'):
            self.assertIn(path, wm,
                          '⚠ **§4.4 那一行的数没有进白名单** ⇒ ⇒ '
                          '**§0.1 那一行还是没人核**')
            self.assertTrue(isinstance(wm[path], (tuple, list)) and wm[path],
                            '⚠ **键路径必须是非空元组**（§5.84）')

    def test_the_declaration_uses_the_shared_implementation(self):
        """⚠⚠⚥ **判定必须走共享实现**（推广规则第二百一十版：一份实现，两个去处）。"""
        import _declared_vs_measured as DVM
        sentinel = object()
        original = DVM.declared_vs_measured
        try:
            DVM.declared_vs_measured = lambda *a, **k: sentinel
            self.assertIs(PROBE.declared_section({}, None), sentinel,
                          '⚠ **本探针没有走共享实现** ⇒ ⇒ **两边会分叉**')
        finally:
            DVM.declared_vs_measured = original

    def test_the_readings_are_collected_from_its_own_sections(self):
        """⚠ **只拿【自己】的读数段** ⇒ ⇒ **不读别的探针的输出**（§4.9 守住）。"""
        import _declared_vs_measured as DVM
        payload = {'assets': {'count': 23},
                   'authorisation': {'allowed_count': 12,
                                     'denied_count': 11},
                   'coverage_gaps': {'work-agent_assets': {'count': 16}},
                   'summary': {'coverage_gap_total': 22}}
        # ⚠⚠⚥ **必须走 `declared_section`（真的那条接线）** ——
        #   ⚠ **直接调 `collect_readings` 测的是【共享实现】**，
        #   ⚠ **而本探针可能把【自己的读数段】接错了** ⇒ ⇒ **测不到**
        #   ⇒ ⇒ ✅ **所以这里走真入口**（⚠ **判据要打在接线上**，规则第二百零三版）
        out = PROBE.declared_section(
            payload, str(ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'))
        readings = out.get('readings') or {}
        self.assertEqual(readings.get('compute_capability.declared_assets'), 23)
        self.assertEqual(readings.get('compute_capability.authorised_assets'), 12)
        self.assertEqual(readings.get('compute_capability.unauthorised_assets'), 11)
        self.assertEqual(readings.get('compute_capability.one_place_assets'), 16)  # ⚠ 夹具值（合成源，不是实物读数）
        self.assertEqual(readings.get('compute_capability.coverage_gap_total'), 22)

    def test_an_unreadable_store_is_not_zero(self):
        """⚠⚠⚥ **读不到 ≠ 0**（§5.60）—— ⚠ `coverage_gaps` 整段读不到时，
        ⚠ **`one_place_assets` 就【没有读数】** ⇒ ⇒ ⚠ **不许顶替成 0**。"""
        import _declared_vs_measured as DVM
        readings = DVM.collect_readings(
            {'coverage_gaps': {}, 'summary': {'coverage_gap_total': 22}},
            PROBE.DECLARED_METRICS)
        self.assertNotIn('compute_capability.one_place_assets', readings)
        self.assertIn('compute_capability.coverage_gap_total', readings)

    def test_the_real_registry_matches_the_declared_numbers(self):
        """⚠⚠⚥ **真实仓的读数必须与 §0.1 声明的数一致**（§5.88 的钉子）。

        ⚠ **用仓里的真实 `config/assets.json`** ⇒ ⇒ **不是合成夹具**
        ⇒ ⇒ ⚠ **这一条要是红的 ⇒ §0.1 §4.4 那一行的数又腐了**。
        """
        assets = PROBE.load_assets(str(ROOT))
        allowed, denied = PROBE.authorised_assets(
            assets.get('assets') or [], assets.get('in_scope_domains'))
        self.assertEqual(assets.get('count'), 29)  # 2026-11-06: +unit-studio +ugnas-unit  # 2026-11-02: +i9-14900 升格入账
        self.assertEqual(len(allowed), 11)
        self.assertEqual(len(denied), 18)  # 2026-11-06: +studio（studio 转入单位域 ⇒ 不再属可测面）  # 2026-11-06: +unit-studio +ugnas-unit（skip_pending_authorization）


# ── §5.100：读数降级必须显式（PyYAML 维度） ─────────────────────────────

class TestFullReaderSelection(unittest.TestCase):
    """⚠⚠⚥ **§5.100：尺子必须「读得全」** —— ⚠ **只齐一个依赖 ⇒ 读数必然降级**。

    ⚠⚠⚥ **实测（mini · 2026-10-25）**：`/opt/homebrew/bin/python3.13`
    **有 `tomllib`、没有 `PyYAML`** ⇒ ⇒ ⚠ **旧口径只看 tomllib ⇒ 不重启**
    ⇒ ⇒ ⚠ **四张 YAML 注册表整层 `NO_PYYAML`** ⇒ ⇒ ⚠ **差集少报 2 台**
    （`one_place_assets` **16→18** / `coverage_gap_total` **22→24**）
    ⇒ ⇒ ⚠ **而 §0.1 的声明恰好等于那个【降级读数】⇒ 假绿**
    ⇒ ⇒ ⚠ **MBP 三个解释器都有 PyYAML ⇒ 这条是 mini 专属**。
    """

    def _fake_interp(self, tmp, name):
        path = os.path.join(tmp, name)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('#!/bin/sh\n')
        return path

    def test_a_candidate_without_pyyaml_is_skipped(self):
        """⚠⚠⚥ **只带 `tomllib` 的候选必须被跳过** —— ⚠ **这正是 mini 的 3.13**。

        ⚠ **判据形状**：⚠ **两个候选都「有 tomllib」** ⇒ ⇒ ⚠ **只有靠 PyYAML
        判定才能把它们区分开** ⇒ ⇒ ⚠ **若选择器只问 tomllib ⇒ 必选错**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            a = self._fake_interp(tmp, 'python-a')
            b = self._fake_interp(tmp, 'python-b')
            chosen = PROBE.pick_local_python(
                candidates=[a, b],
                has_tomllib=lambda p: True,      # ⚠ 两个都有 tomllib
                has_pyyaml=lambda p: p == b)     # ⚠ 只有 b 有 PyYAML
            self.assertEqual(
                chosen, b,
                '⚠⚠⚥ **只带 tomllib 的候选被选中了 ⇒ 读数必然降级**'
                '（⚠ **mini 的 3.13 正是这种解释器** ⇒ §5.100 的假绿就是这么来的**）')

    def test_the_current_interpreter_is_kept_only_when_it_reads_everything(self):
        """⚠ **当前解释器两个依赖都齐 ⇒ 不换**（不白白重启一次）。"""
        chosen = PROBE.pick_local_python(
            candidates=[], has_tomllib=lambda p: True,
            has_pyyaml=lambda p: True)
        self.assertEqual(chosen, sys.executable)

    def test_reexec_triggers_when_only_pyyaml_is_missing(self):
        """⚠⚠⚥ **缺 PyYAML 也必须换解释器** —— ⚠ **旧口径在这里放过 mini 的 3.13**。

        ⚠ **这正是 §5.100 那条假绿的入口**：⚠ **不换 ⇒ 四张注册表读不到
        ⇒ 差集少报 ⇒ 而声明恰好等于那个降级读数 ⇒ 绿**。
        """
        self.assertTrue(
            PROBE._should_reexec(has_tomllib=True, has_pyyaml=False,
                                 sentinel_set=False,
                                 interp='/opt/homebrew/bin/python3',
                                 current='/usr/bin/python3'),
            '⚠⚠⚥ **缺 PyYAML 却不重启 ⇒ 读数降级 ⇒ 假绿**（⚠ **mini 的 3.13**）')

    def test_reexec_does_not_trigger_when_both_dependencies_are_present(self):
        """⚠ **两个依赖都齐 ⇒ 一次都不重启**（CI 上不该发生）。"""
        self.assertFalse(
            PROBE._should_reexec(has_tomllib=True, has_pyyaml=True,
                                 sentinel_set=False,
                                 interp='/opt/homebrew/bin/python3',
                                 current='/usr/bin/python3'))

    def test_the_probe_source_keeps_the_pyyaml_floor(self):
        """⚠ **源码里必须留着这条纪律的说明** —— 否则后人会把它删掉。

        ⚠⚠⚥ **§5.100 的教训**：`tomllib` 的那道地板写得很清楚 ⇒ ⇒ ⚠ **于是
        「只差一个依赖」这件事看起来就【不着急】** ⇒ ⇒ ⚠ **而它正是假绿的入口**。
        """
        src = (ROOT / 'scripts' / 'compute_capability_probe.py').read_text(
            encoding='utf-8')
        self.assertIn('has_pyyaml', src)
        self.assertIn('NO_PYYAML', src)


class TestDegradedReaderIsVisible(Fixture):
    """⚠⚠⚥ **§5.100：读不到不许静默** —— ⚠ **必须点名「哪几张没读全、因为什么」**。"""

    def test_the_summary_is_not_degraded_when_every_registry_is_read(self):
        """⚠ **全部读得到 ⇒ 不标降级**（不制造噪音）。

        ⚠⚠⚥ **§5.52 纪律**：⚠ **本机有没有 `PyYAML` 会改变这条测试走哪条分支**
        ⇒ ⇒ ⚠ **没有 PyYAML 时四张 YAML 注册表必然读不到 ⇒ 必然标降级**
        ⇒ ⇒ ✅ **所以本机没有 PyYAML 时【跳过】**（⚠ **仓里既有的 `requires_yaml` 先例**）
        ⇒ ⇒ ⚠ **另一条「读不到必须点名」的测试不依赖本机** ⇒ ⇒ **降级标记始终有人盯**。
        """
        if PROBE._yaml() is None:
            self.skipTest('本机无 PyYAML ⇒ YAML 注册表必然读不到 ⇒ 这条本机不可测')
        data = self.audit()
        self.assertFalse(data['summary'].get('reader_degraded'),
                         '⚠⚠⚥ **全部读得到却标了降级 ⇒ 判据自身坏了**')
        self.assertEqual(data['summary'].get('reader_degraded_registries'), [])

    def test_the_summary_names_the_degraded_registries(self):
        """⚠⚠⚥ **读不到的那几张必须被点名**（含原因）。

        ⚠ **夹具**：`omostation_dir` 指向**不存在的目录** ⇒ 那两张 YAML 注册表
        读不到 ⇒ ⇒ ⚠ **不依赖本机装没装 PyYAML**（⚠ **§5.52 纪律**）。
        """
        data = self.audit(omostation_dir=str(self.missing))
        degraded = data['summary'].get('reader_degraded_registries') or []
        self.assertTrue(
            degraded,
            '⚠⚠⚥ **读不到却一个字都没报 ⇒ 静默降级 ⇒ 假绿的温床**')
        self.assertTrue(
            any('omostation_nodes' in d for d in degraded),
            '⚠⚠⚥ **点名的必须是【那张真的读不到的表】**，实际 %r' % degraded)
        self.assertTrue(
            all(':' in d for d in degraded),
            '⚠⚠⚥ **每一条都必须带原因**（`表:原因`），实际 %r' % degraded)


if __name__ == '__main__':
    unittest.main()
