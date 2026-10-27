"""bot 派工端只读探针的合同测试。

这个探针回答的是「派工端到底能不能把工单送出去」——
它自己的合同测试必须守住**这一轮反复出现的那几条**：

  * **未测 ≠ 0** —— 没读到 `/metrics` 就没有工单数，绝不显示 0
  * **未测 ≠ 无异常** —— 没测就不许说「✓ 无异常」（**假绿比假红更隐蔽**）
  * **refused ≠ unreachable ≠ 没装** —— 三件事三个读数，不许合并
  * **声明 vs 实测**要分出 CONSISTENT / DRIFT / UNDECIDED 三态，
    「声明说没盘点 ＋ 实测端口关」既不是一致、也不是矛盾 —— 是**无法定性**
  * **只读** —— 离线模式**不发任何网络请求**、**不 SSH 进 bot**、**不写任何文件**
  * **矛盾判红、缺口不判红** —— 「已知未完成」不是漂移，判红就是假红
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import socket
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'bot_dispatch_probe.py'


def load_module():
    spec = importlib.util.spec_from_file_location('bot_dispatch_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()

OPS = 'scripts/ops_engine/config/ops_config.json'
ASSETS = 'config/assets.json'
JOBS = 'scripts/daily_jobs.sh'
CSVF = 'local-brain-agent-handoff-v4/docs/04-ASSET-INVENTORY.csv'
MDF = 'tasks/MINI-INVENTORY.md'

BOTS = [
    ('192.168.77.21', 'bot-01'),
    ('192.168.77.22', 'bot-02'),
    ('192.168.77.23', 'bot-03'),
    ('192.168.77.24', 'bot-04'),
    ('192.168.77.25', 'bot-05'),
]


def health(worker_id='bot-01', protocol='lb-task/0.1', ok=True):
    return {'ok': ok, 'worker_id': worker_id, 'protocol': protocol,
            'uptime_seconds': 100}


def metrics(total=0):
    return {'metrics': {'total': total, 'succeeded': 0, 'failed': 0,
                        'rejected': 0, 'by_cmd': {}}}


def rec(ip, tcp='OPEN', h=None, m=None):
    return {'ip': ip, 'tcp': tcp, 'health': h, 'metrics': m}


def listening_ips(ips=None, total=0):
    """4 台在监听（bot-05 不给记录 —— 那是「读不到」那一档）。"""
    out = []
    for ip, name in (ips or BOTS):
        if ip == '192.168.77.25':
            continue
        out.append(rec(ip, 'OPEN', health(worker_id=name), metrics(total)))
    return out


def all_listening_ips(total=0):
    return [rec(ip, 'OPEN', health(worker_id=name), metrics(total))
            for ip, name in BOTS]


def with_refused(results=None):
    """加上 bot-05：主机在、端口无服务（**≠ 不可达，≠ 没装**）。"""
    out = list(results if results is not None else listening_ips())
    out.append(rec('192.168.77.25', 'REFUSED'))
    return out


class Fixture(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name) / 'repo'
        (self.repo / 'scripts' / 'ops_engine' / 'config').mkdir(parents=True)
        (self.repo / 'config').mkdir(parents=True)
        (self.repo / 'local-brain-agent-handoff-v4' / 'docs').mkdir(
            parents=True)
        (self.repo / 'tasks').mkdir(parents=True)
        self.write_ops()
        self.write_assets()
        self.write_jobs()
        self.write_csv()
        self.write_md()

    def write(self, rel, text):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def write_ops(self, bots=None):
        pool = []
        for ip, name in (bots if bots is not None else BOTS):
            pool.append({'ip': ip, 'hostname': name, 'type': 'bot',
                         'role': 'idle', 'os_version': 'Debian 13',
                         'cpu_cores': 4, 'memory_gb': 16})
        self.write(OPS, json.dumps({'bots_fleet': pool}, ensure_ascii=False))

    def write_assets(self, with_ip=False):
        assets = []
        for i in range(1, 6):
            specs = {}
            if with_ip:
                specs['ip'] = '192.168.77.%d' % (20 + i)
            assets.append({
                'asset_id': 'intel-mini-%02d' % i,
                'kind': 'physical', 'domain': 'home',
                'role': '家庭域待接入 Intel mini 候选，**逐机身份未确认**',
                'authority_path': OPS,
                'observed_specs': specs,
                'observed_at': None,
                'reachability': 'UNKNOWN',
                'collection_policy': 'skip_pending_authorization',
            })
        self.write(ASSETS, json.dumps({'assets': assets},
                                      ensure_ascii=False))

    def write_jobs(self, text=None):
        self.write(JOBS, text if text is not None else (
            '#!/bin/bash\nW101="http://192.168.77.11:8080"\n'
            'W102="http://192.168.77.12:8080"\nsubmit "$W101" ...\n'))

    def write_csv(self, installed_upto=3):
        """`installed_upto` 决定前几台声明为「实机已验证」——
        用来造「声明与实测完全一致」的干净场景。"""
        rows = ['asset,planned_name,site,os,cpu_arch,ram,storage,role,'
                'evidence,notes']
        ids = {1: '8fab20ecaa1f423e85e68cf1319c5f08',
               2: '99bb80bb7cbd4ad1b9fe74847afd1802',
               3: 'f0bdb31f1234567890abcdefabcdef12'}
        for i in range(1, 6):
            ev = ('实机已验证 2026-10-20' if i <= installed_upto
                  else '已购; 未盘点')
            notes = ('管理192.168.77.%d; machine-id %s; 仅密钥SSH'
                     % (20 + i, ids.get(i, 'x')))
            rows.append('Mac mini Intel #%d,bot-%02d,单位实验网,Debian 13,'
                        'Intel i5 4C,16GB,256GB,角色%d,%s,%s'
                        % (i, i, i, ev, notes))
        self.write(CSVF, '\n'.join(rows) + '\n')

    def write_md(self):
        self.write(MDF, (
            '# mini 盘点\n\n'
            '| bot-01 | 2011 Mac mini | 4C | 207G | Debian 13，machine-id '
            '`8fab20ecaa1f423e85e68cf1319c5f08` | 192.168.77.21，仅密钥 | '
            '状态与通知 | 备注 |\n'
            '| bot-02 | 2011 Mac mini | 4C | 207G | Debian 13，machine-id '
            '`99bb80bb7cbd4ad1b9fe74847afd1802` | 192.168.77.22，仅密钥 | '
            '材料预处理 | 备注 |\n'
            '| bot-03 | 2011 Mac mini | 4C | 312G | Debian 13，machine-id '
            '`f0bdb31f…` | 192.168.77.23，仅密钥 | 公开采集 | 备注 |\n'
            '| bot-04 | 待盘点 | | | | | 可信测试 | |\n'
            '| bot-05 | 待盘点 | | | | | 冷备 | |\n'))

    # —— 断言辅助 ——
    def audit(self, **kw):
        kw.setdefault('root', str(self.repo))
        kw.setdefault('workspace', str(self.repo / 'nowhere'))
        return PROBE.audit(**kw)

    def fleet(self, results=None, **kw):
        """把 `run_measure` 换成固定读数（不发网络请求）。"""
        payload = {'measured': True, 'error': None, 'host': 'fake',
                   'results': results if results is not None
                   else listening_ips()}
        original = PROBE.run_measure
        PROBE.run_measure = lambda *a, **k: payload
        self.addCleanup(lambda: setattr(PROBE, 'run_measure', original))
        return self.audit(mode='fleet', **kw)

    def run_cli(self, argv):
        """**必须**把 --root 指到夹具 —— 否则 CLI 测试会打到真仓库。"""
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf_out), \
                contextlib.redirect_stderr(buf_err):
            rc = PROBE.main(['--root', str(self.repo),
                             '--workspace', str(self.repo / 'nowhere')]
                            + list(argv))
        return rc, buf_out.getvalue(), buf_err.getvalue()


# ── 只读性 ──────────────────────────────────────────────────────────

class TestReadOnly(Fixture):
    def test_offline_mode_opens_no_socket(self):
        """离线模式**一个 socket 都不许开**。"""
        def boom(*a, **k):
            raise AssertionError('离线模式不许发网络请求')
        original = socket.socket
        socket.socket = boom
        self.addCleanup(lambda: setattr(socket, 'socket', original))
        data = self.audit(mode='offline')
        self.assertEqual(data['summary']['bots_not_measured'], 5)

    def test_offline_mode_runs_no_subprocess(self):
        def boom(*a, **k):
            raise AssertionError('离线模式不许起子进程')
        original = PROBE._br.run_bounded
        PROBE._br.run_bounded = boom
        self.addCleanup(lambda: setattr(PROBE._br, 'run_bounded', original))
        self.audit(mode='offline')

    def test_probe_writes_no_file(self):
        before = {p: p.read_bytes() for p in self.repo.rglob('*')
                  if p.is_file()}
        self.audit(mode='offline')
        after = {p: p.read_bytes() for p in self.repo.rglob('*')
                 if p.is_file()}
        self.assertEqual(before, after)

    def test_default_does_not_ssh_into_bot(self):
        """默认**不许** SSH 进 bot —— 那是写不进 bot 的动作。"""
        def boom(*a, **k):
            raise AssertionError('默认不许 SSH 进 bot')
        original = PROBE.probe_machine_id
        PROBE.probe_machine_id = boom
        self.addCleanup(lambda: setattr(PROBE, 'probe_machine_id', original))
        self.fleet()

    def test_probe_ssh_is_opt_in_only(self):
        calls = []
        original = PROBE.probe_machine_id
        PROBE.probe_machine_id = lambda ip, **k: calls.append(ip) or {
            'state': 'READ', 'machine_id': 'abc12345', 'detail': None}
        self.addCleanup(lambda: setattr(PROBE, 'probe_machine_id', original))
        self.fleet(probe_ssh=True)
        self.assertEqual(len(calls), 5)


# ── 「未测 ≠ 0」 ────────────────────────────────────────────────────

class TestUnmeasuredIsNotZero(Fixture):
    def test_fleet_unmeasured_gives_none_not_zero(self):
        """测失败 ⇒ 工单总数是 None，**不是 0**。"""
        original = PROBE.run_measure
        PROBE.run_measure = lambda *a, **k: {
            'measured': False, 'error': '断了', 'results': [], 'host': 'x'}
        self.addCleanup(lambda: setattr(PROBE, 'run_measure', original))
        data = self.audit(mode='fleet')
        self.assertIsNone(data['summary']['jobs_total_known'])
        self.assertEqual(data['summary']['jobs_bots_observed'], 0)

    def test_zero_metrics_is_a_real_zero(self):
        """读到了 metrics、值就是 0 ⇒ **真的是 0**。"""
        data = self.fleet(listening_ips(total=0))
        self.assertEqual(data['summary']['jobs_total_known'], 0)
        self.assertEqual(data['summary']['jobs_bots_observed'], 4)

    def test_unobserved_bot_not_counted_in_total(self):
        """bot-05 读不到 ⇒ 不计入总数，但**要报有几台读不到**。"""
        data = self.fleet(listening_ips())
        s = data['summary']
        self.assertEqual(s['jobs_bots_observed'], 4)
        self.assertEqual(s['jobs_bots_unobserved'], 1)

    def test_metrics_without_total_is_unreadable_not_zero(self):
        """/metrics 回了 dict 但**没有 total** ⇒ 读不到，**不是 0**。"""
        results = [rec('192.168.77.21', 'OPEN', health('bot-01'),
                       {'metrics': {'succeeded': 3}})]
        data = self.fleet(results)
        self.assertIsNone(data['summary']['jobs_total_known'])
        self.assertEqual(data['summary']['jobs_bots_observed'], 0)

    def test_partial_metrics_total_only_over_observed(self):
        results = [rec('192.168.77.21', 'OPEN', health('bot-01'), metrics(7)),
                   rec('192.168.77.22', 'OPEN', health('bot-02'), metrics(3))]
        data = self.fleet(results)
        self.assertEqual(data['summary']['jobs_total_known'], 10)
        self.assertEqual(data['summary']['jobs_bots_observed'], 2)


# ── 「未测 ≠ 无异常」（假绿） ───────────────────────────────────────

class TestNoFalseGreen(Fixture):
    def test_offline_verdict_is_not_ok(self):
        data = self.audit(mode='offline')
        self.assertEqual(data['summary']['verdict'], 'OFFLINE_ONLY')
        self.assertNotEqual(data['summary']['verdict'], 'OK')

    def test_unmeasured_verdict_is_not_ok(self):
        original = PROBE.run_measure
        PROBE.run_measure = lambda *a, **k: {
            'measured': False, 'error': '断了', 'results': [], 'host': 'x'}
        self.addCleanup(lambda: setattr(PROBE, 'run_measure', original))
        data = self.audit(mode='fleet')
        self.assertNotEqual(data['summary']['verdict'], 'OK')

    def test_all_unreachable_is_wrong_host_not_broken_bots(self):
        """全 timeout ＝ **宿主选错**（mini 不在 bot 网段上），
        不是「bot 全坏了」—— 混成一个判定会让人去追不存在的故障。"""
        results = [rec(ip, 'TIMEOUT') for ip, _ in BOTS]
        data = self.fleet(results)
        self.assertEqual(data['summary']['verdict'], 'NETWORK_UNREACHABLE')
        self.assertEqual(data['summary']['bots_unreachable'], 5)

    def test_clean_fleet_is_ok(self):
        """声明与实测**完全一致**时才是 OK —— 「干净」要造得出来。"""
        self.write_csv(installed_upto=5)
        data = self.fleet(all_listening_ips())
        self.assertEqual(data['summary']['verdict'], 'OK')

    def test_refused_bot_is_drifted(self):
        results = with_refused()
        data = self.fleet(results)
        self.assertEqual(data['summary']['verdict'], 'DRIFTED')
        self.assertEqual(data['summary']['bots_refused'], 1)

    def test_render_never_prints_green_when_unmeasured(self):
        original = PROBE.run_measure
        PROBE.run_measure = lambda *a, **k: {
            'measured': False, 'error': '断了', 'results': [], 'host': 'x'}
        self.addCleanup(lambda: setattr(PROBE, 'run_measure', original))
        text = PROBE.render(self.audit(mode='fleet'))
        self.assertNotIn('✓ 无异常', text)


# ── refused / unreachable / 没装 是三件事 ───────────────────────────

class TestStateSeparation(Fixture):
    def test_refused_is_not_unreachable(self):
        self.assertEqual(PROBE.classify(rec('1.1.1.1', 'REFUSED')), 'REFUSED')
        self.assertEqual(PROBE.classify(rec('1.1.1.1', 'TIMEOUT')),
                         'UNREACHABLE')

    def test_refused_maps_to_port_closed_not_absent(self):
        """端口拒连 ＝ **机器在、端口没服务**；它**证明不了机器没装**。"""
        self.assertEqual(PROBE.measured_state('REFUSED'), 'PORT_CLOSED')
        self.assertNotEqual(PROBE.measured_state('REFUSED'), 'NOT_INSTALLED')

    def test_not_measured_state(self):
        self.assertEqual(PROBE.classify({'tcp': None}), 'NOT_MEASURED')
        self.assertEqual(PROBE.measured_state('NOT_MEASURED'), 'NOT_MEASURED')

    def test_open_but_unhealthy(self):
        r = rec('1.1.1.1', 'OPEN', {'ok': False})
        self.assertEqual(PROBE.classify(r), 'OPEN_BUT_UNHEALTHY')


# ── 声明 vs 实测 ───────────────────────────────────────────────────

class TestDeclarationVsMeasured(Fixture):
    def test_declared_installed_and_running_is_consistent(self):
        data = self.fleet()
        by = {b['declared_hostname']: b for b in data['bots']}
        self.assertEqual(by['bot-01']['cross_check'], 'CONSISTENT')

    def test_declared_not_inventoried_but_running_is_drift(self):
        """声明「未盘点」＋ 实测在跑 ＝ **真的对不上**。"""
        data = self.fleet()
        by = {b['declared_hostname']: b for b in data['bots']}
        self.assertEqual(by['bot-04']['cross_check'], 'DRIFT')
        self.assertEqual(by['bot-04']['declared_state'], 'NOT_INVENTORIED')
        self.assertEqual(by['bot-04']['measured_state'], 'RUNNING')

    def test_declared_not_inventoried_and_port_closed_is_undecided(self):
        """声明「未盘点」＋ 实测「端口关」⇒ **分不清没装还是装了没起**。"""
        data = self.fleet(with_refused())
        by = {b['declared_hostname']: b for b in data['bots']}
        self.assertEqual(by['bot-05']['cross_check'], 'UNDECIDED')

    def test_undecided_is_not_drift(self):
        self.assertEqual(PROBE.cross_check('NOT_INVENTORIED', 'PORT_CLOSED'),
                         'UNDECIDED')
        self.assertEqual(PROBE.cross_check('NOT_INVENTORIED', 'UNREACHABLE'),
                         'UNDECIDED')

    def test_declared_installed_but_port_closed_is_drift(self):
        self.assertEqual(PROBE.cross_check('INSTALLED_VERIFIED',
                                           'PORT_CLOSED'), 'DRIFT')

    def test_not_measured_cross_check_is_not_measured(self):
        self.assertEqual(PROBE.cross_check('INSTALLED_VERIFIED',
                                           'NOT_MEASURED'), 'NOT_MEASURED')

    def test_unknown_declaration_is_undecided(self):
        self.assertEqual(PROBE.cross_check('UNKNOWN', 'RUNNING'), 'UNDECIDED')

    def test_classify_declared_state(self):
        self.assertEqual(PROBE.classify_declared_state('实机已验证 2026-10-20'),
                         'INSTALLED_VERIFIED')
        self.assertEqual(PROBE.classify_declared_state('已购; 未盘点'),
                         'NOT_INVENTORIED')
        self.assertEqual(PROBE.classify_declared_state(''), 'UNKNOWN')


# ── machine-id 两处对账 ────────────────────────────────────────────

class TestMachineIdAgreement(Fixture):
    def test_two_sources_agree(self):
        data = self.audit(mode='offline')
        by = {b['declared_hostname']: b for b in data['bots']}
        self.assertEqual(by['bot-01']['machine_id_agreement'], 'CONSISTENT')

    def test_truncated_id_is_not_a_conflict(self):
        """MD 里写 `f0bdb31f…`（截断）—— **前缀相容不算矛盾**。"""
        data = self.audit(mode='offline')
        by = {b['declared_hostname']: b for b in data['bots']}
        self.assertEqual(by['bot-03']['machine_id_agreement'], 'CONSISTENT')

    def test_conflicting_ids_are_drift(self):
        self.write_csv()
        self.write(CSVF, 'asset,planned_name,site,os,cpu_arch,ram,storage,'
                         'role,evidence,notes\n'
                         'Mac mini Intel #1,bot-01,单位实验网,Debian 13,x,'
                         '16GB,256GB,角色,实机已验证,'
                         'machine-id 11111111111111111111111111111111\n')
        data = self.audit(mode='offline')
        by = {b['declared_hostname']: b for b in data['bots']}
        self.assertEqual(by['bot-01']['machine_id_agreement'], 'CONFLICT')
        self.assertEqual(data['summary']['machine_id_conflict'], 1)
        self.assertTrue(any(d['kind'] == 'machine_id_conflict'
                            for d in data['registry_drift']))

    def test_single_source_is_single_not_conflict(self):
        verdict, _d = PROBE.machine_id_agreement(
            [{'source': 'a', 'value': 'abc12345'}])
        self.assertEqual(verdict, 'SINGLE')

    def test_no_source_is_unknown(self):
        verdict, _d = PROBE.machine_id_agreement([])
        self.assertEqual(verdict, 'UNKNOWN')


# ── 身份与协议核对 ─────────────────────────────────────────────────

class TestIdentity(Fixture):
    def test_matching_worker_id(self):
        data = self.fleet()
        by = {b['declared_hostname']: b for b in data['bots']}
        self.assertTrue(by['bot-01']['identity_ok'])
        self.assertEqual(data['summary']['identity_mismatch'], 0)

    def test_mismatched_worker_id_is_flagged(self):
        results = [rec('192.168.77.21', 'OPEN', health('bot-99'),
                       metrics(0))]
        data = self.fleet(results)
        self.assertFalse(data['bots'][0]['identity_ok'])
        self.assertEqual(data['summary']['identity_mismatch'], 1)
        self.assertEqual(data['summary']['verdict'], 'DRIFTED')

    def test_protocol_mismatch_is_flagged(self):
        results = [rec('192.168.77.21', 'OPEN',
                       health('bot-01', protocol='lb-task/0.9'), metrics(0))]
        data = self.fleet(results)
        self.assertFalse(data['bots'][0]['protocol_ok'])
        self.assertEqual(data['summary']['protocol_mismatch'], 1)

    def test_identity_unchecked_when_no_health(self):
        data = self.fleet([rec('192.168.77.21', 'REFUSED')])
        self.assertIsNone(data['bots'][0]['identity_ok'])
        self.assertEqual(data['summary']['identity_checked'], 0)


# ── 派工目标 ───────────────────────────────────────────────────────

class TestDispatchTargets(Fixture):
    def test_targets_are_parsed(self):
        data = self.audit(mode='offline')
        self.assertEqual(data['summary']['dispatch_targets'], 2)
        self.assertEqual(data['dispatch_targets']['targets'][0]['name'],
                         'W101')

    def test_no_bot_in_targets_is_unwired(self):
        data = self.audit(mode='offline')
        self.assertEqual(data['summary']['bot_dispatch_targets'], 0)
        self.assertTrue(data['summary']['dispatch_unwired'])

    def test_bot_in_targets_is_wired(self):
        self.write_jobs('W101="http://192.168.77.21:8080"\n')
        data = self.audit(mode='offline')
        self.assertEqual(data['summary']['bot_dispatch_targets'], 1)
        self.assertFalse(data['summary']['dispatch_unwired'])

    def test_missing_jobs_file_is_read_error_not_empty(self):
        os.remove(self.repo / JOBS)
        data = self.audit(mode='offline')
        self.assertIsNotNone(data['dispatch_targets']['error'])
        self.assertIsNone(data['summary']['dispatch_targets'])
        self.assertFalse(data['summary']['dispatch_unwired'])


# ── 退出码 ─────────────────────────────────────────────────────────

class TestExitCodes(Fixture):
    def test_registry_drift_gate_returns_2(self):
        self.write_ops([('192.168.77.21', 'bot-01'),
                        ('192.168.77.21', 'bot-02')])
        rc, _o, err = self.run_cli(['--fail-on-registry-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('声明漂移', err)

    def test_registry_drift_gate_is_quiet_when_clean(self):
        rc, _o, _e = self.run_cli(['--fail-on-registry-drift'])
        self.assertEqual(rc, 0)

    def test_pool_level_link_is_a_gap_not_drift(self):
        """「逐机还没连线」是**已知缺口**，**不判红**。"""
        data = self.audit(mode='offline')
        self.assertEqual(data['summary']['registry_drift'], 0)
        kinds = {g['kind'] for g in data['registry_gaps']}
        self.assertIn('pool_level_link_only', kinds)
        rc, _o, _e = self.run_cli(['--fail-on-registry-drift'])
        self.assertEqual(rc, 0)

    def test_worker_down_gate_returns_7(self):
        original = PROBE.run_measure
        results = with_refused()
        PROBE.run_measure = lambda *a, **k: {
            'measured': True, 'error': None, 'host': 'x', 'results': results}
        self.addCleanup(lambda: setattr(PROBE, 'run_measure', original))
        rc, _o, err = self.run_cli(['--mode', 'fleet',
                                    '--fail-on-worker-down'])
        self.assertEqual(rc, 7)
        self.assertIn('worker 未监听', err)

    def test_identity_mismatch_gate_returns_8(self):
        results = [rec('192.168.77.21', 'OPEN', health('bot-99'),
                       metrics(0))]
        original = PROBE.run_measure
        PROBE.run_measure = lambda *a, **k: {
            'measured': True, 'error': None, 'host': 'x', 'results': results}
        self.addCleanup(lambda: setattr(PROBE, 'run_measure', original))
        rc, _o, err = self.run_cli(['--mode', 'fleet',
                                    '--fail-on-identity-mismatch'])
        self.assertEqual(rc, 8)
        self.assertIn('身份不符', err)

    def test_unwired_dispatch_gate_returns_9(self):
        rc, _o, err = self.run_cli(['--fail-on-unwired-dispatch'])
        self.assertEqual(rc, 9)
        self.assertIn('bot 池未接入派工目标', err)

    def test_gates_are_off_by_default(self):
        rc, _o, _e = self.run_cli([])
        self.assertEqual(rc, 0)

    def test_bad_mode_is_usage_error(self):
        with self.assertRaises(SystemExit):
            self.run_cli(['--mode', 'nope'])


# ── 输出 ───────────────────────────────────────────────────────────

class TestOutput(Fixture):
    def test_json_is_machine_readable(self):
        rc, out, _e = self.run_cli(['--json'])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertIn('summary', data)
        self.assertIn('bots', data)

    def test_json_has_no_jobs_zero_when_unmeasured(self):
        rc, out, _e = self.run_cli(['--json'])
        data = json.loads(out)
        self.assertIsNone(data['summary']['jobs_total_known'])

    def test_render_offline(self):
        data = self.audit(mode='offline')
        text = PROBE.render(data)
        self.assertIn('离线', text)
        self.assertNotIn('✓ 无异常', text)

    def test_render_reports_unmeasured_jobs(self):
        data = self.audit(mode='offline')
        text = PROBE.render(data)
        self.assertIn('未测', text)

    def test_render_lists_dispatcher_code(self):
        data = self.audit(mode='offline')
        text = PROBE.render(data)
        self.assertIn('派工器代码', text)


# ── 注册表解析 ─────────────────────────────────────────────────────

class TestRegistryParsing(Fixture):
    def test_bot_pool_fields(self):
        pool = PROBE.load_bot_pool(str(self.repo))
        self.assertEqual(len(pool['bots']), 5)
        self.assertEqual(pool['bots'][0]['hostname'], 'bot-01')
        self.assertEqual(pool['bots'][0]['ip'], '192.168.77.21')

    def test_missing_config_is_error_not_empty(self):
        os.remove(self.repo / OPS)
        pool = PROBE.load_bot_pool(str(self.repo))
        self.assertIsNotNone(pool['error'])
        self.assertEqual(pool['bots'], [])

    def test_broken_json_is_error(self):
        self.write(OPS, '{not json')
        pool = PROBE.load_bot_pool(str(self.repo))
        self.assertIsNotNone(pool['error'])

    def test_asset_link_is_pool_level_only(self):
        assets = PROBE.load_asset_links(str(self.repo))
        self.assertEqual(assets['link'], 'POOL_LEVEL_ONLY')
        self.assertEqual(len(assets['assets']), 5)

    # ⚠ §5.40：`assets.json` **禁止**存 IPv4 ⇒ 「按 IP 连线」与
    #   「同 IP 不同 hostname」**结构上不可达** ⇒ 那两条判据已删，
    #   替代品是**物理身份**口径（见 TestMachineAnchors）。

    def test_incomplete_bot_entry_is_drift(self):
        self.write_ops([('192.168.77.21', 'bot-01'), (None, 'bot-02')])
        data = self.audit(mode='offline')
        self.assertTrue(any(d['kind'] == 'incomplete_bot_entry'
                            for d in data['registry_drift']))

    def test_duplicate_dispatch_target_is_drift(self):
        self.write_jobs('W101="http://192.168.77.11:8080"\n'
                        'W102="http://192.168.77.11:8080"\n')
        data = self.audit(mode='offline')
        self.assertTrue(any(d['kind'] == 'duplicate_dispatch_target'
                            for d in data['registry_drift']))

    def test_dispatcher_code_lookup_is_derived_not_hardcoded(self):
        ws = self.repo / 'ws' / 'projects' / 'aetherforge' / 'packages' \
            / 'mesh' / 'src' / 'compute_mesh' / 'worker'
        ws.mkdir(parents=True)
        (ws / 'dispatcher.py').write_text('# x\n', encoding='utf-8')
        hits = PROBE.find_dispatcher_code(str(self.repo / 'ws'))
        self.assertEqual(hits, ['projects/aetherforge/packages/mesh/src/'
                                'compute_mesh/worker/dispatcher.py'])

    def test_dispatcher_code_absent_is_empty_list(self):
        self.assertEqual(PROBE.find_dispatcher_code(str(self.repo / 'none')),
                         [])


# ── 测量脚本本身 ───────────────────────────────────────────────────

class TestMeasureScript(Fixture):
    def test_script_has_no_placeholders_left(self):
        script = PROBE.MEASURE_SCRIPT.replace('__IPS__', '[]') \
                                      .replace('__PORT__', '8080')
        self.assertNotIn('__IPS__', script)
        self.assertNotIn('__PORT__', script)

    def test_script_only_gets(self):
        """测量脚本**只发 GET** —— 不许出现 POST/PUT。"""
        self.assertNotIn('POST', PROBE.MEASURE_SCRIPT)
        self.assertNotIn('urlopen(url, data', PROBE.MEASURE_SCRIPT)

    def test_script_does_not_write_files(self):
        # `open(` 会命中 `urlopen(` —— 用词边界只抓真正的文件打开
        self.assertIsNone(re.search(r'\bopen\(', PROBE.MEASURE_SCRIPT))
        self.assertNotIn('write', PROBE.MEASURE_SCRIPT)

    def test_run_measure_without_ips_is_not_measured(self):
        out = PROBE.run_measure([], 8080)
        self.assertFalse(out['measured'])

    def test_run_measure_local_uses_same_script(self):
        """本机与 ssh **走同一段脚本** —— 测量逻辑只有一份。"""
        captured = {}
        original = PROBE._br.run_bounded

        def fake(cmd, **kw):
            captured['cmd'] = cmd
            captured['input'] = kw.get('input')
            return {'status': 'OK', 'stdout': '[]', 'stderr': '',
                    'returncode': 0, 'ran': True}
        PROBE._br.run_bounded = fake
        self.addCleanup(lambda: setattr(PROBE._br, 'run_bounded', original))
        out = PROBE.run_measure(['192.168.77.21'], 8080)
        self.assertTrue(out['measured'])
        self.assertIn('192.168.77.21', captured['input'])
        self.assertNotIn('ssh', captured['cmd'])

    def test_run_measure_via_ssh_uses_stdin(self):
        """ssh **必须走 stdin** —— 远端 zsh 会把 `[...]` 当 glob 展开。"""
        captured = {}
        original = PROBE._br.run_bounded

        def fake(cmd, **kw):
            captured['cmd'] = cmd
            captured['input'] = kw.get('input')
            return {'status': 'OK', 'stdout': '[]', 'stderr': '',
                    'returncode': 0, 'ran': True}
        PROBE._br.run_bounded = fake
        self.addCleanup(lambda: setattr(PROBE._br, 'run_bounded', original))
        PROBE.run_measure(['192.168.77.21'], 8080, ssh_alias='mbp')
        self.assertEqual(captured['cmd'][0], 'ssh')
        self.assertIn('192.168.77.21', captured['input'])

    def test_run_measure_failure_is_not_zero(self):
        original = PROBE._br.run_bounded
        PROBE.run_measure = PROBE.run_measure
        PROBE._br.run_bounded = lambda *a, **k: {
            'status': 'FAILED', 'stdout': '', 'stderr': 'boom',
            'returncode': 1, 'ran': True}
        self.addCleanup(lambda: setattr(PROBE._br, 'run_bounded', original))
        out = PROBE.run_measure(['192.168.77.21'], 8080)
        self.assertFalse(out['measured'])
        self.assertIsNotNone(out['error'])


# ── 协议客户端（§5.28 · 推广规则第三十六/二十七版） ────────────────────

class TestProtocolClient(Fixture):
    """「派工端代码在不在」—— **必须区分「扫了没有」与「没有」**。"""

    def _ws(self):
        ws = self.repo / 'ws'
        ws.mkdir(parents=True, exist_ok=True)
        return ws

    def test_client_found_when_code_mentions_protocol(self):
        ws = self._ws()
        (ws / 'projects' / 'app').mkdir(parents=True)
        (ws / 'projects' / 'app' / 'client.py').write_text(
            'PROTO = "lb-task/0.1"\nURL = "http://x:8080/jobs"\n')
        out = PROBE.find_protocol_client(str(ws))
        self.assertEqual(out['verdict'], 'CLIENT_EXISTS')
        self.assertEqual(len(out['hits']), 1)
        self.assertGreaterEqual(out['scanned_files'], 1)

    def test_no_client_when_scanned_but_absent(self):
        ws = self._ws()
        (ws / 'projects').mkdir(parents=True)
        (ws / 'projects' / 'other.py').write_text('x = 1\n')
        out = PROBE.find_protocol_client(str(ws))
        self.assertEqual(out['verdict'], 'NO_CLIENT')
        self.assertEqual(out['hits'], [])
        self.assertGreaterEqual(out['scanned_files'], 1)

    def test_unknown_when_workspace_has_no_code_dirs(self):
        """**推广规则第二十七版**：「没扫到东西」**不是**「没有客户端」。

        workspace 不存在（CI 上就是这样）⇒ 必须报 `UNKNOWN`，
        报 `NO_CLIENT` 就是一个**假 0**。
        """
        out = PROBE.find_protocol_client(str(self.repo / 'nowhere'))
        self.assertEqual(out['verdict'], 'UNKNOWN')
        self.assertNotEqual(out['verdict'], 'NO_CLIENT')
        self.assertEqual(out['scanned_files'], 0)
        # **必须说清「为什么」不可判** —— 「一个目录都没读到」与
        # 「目录读到了但零个代码文件」是两回事。
        self.assertIn('一个代码目录都没有', out['detail'])

    def test_unknown_when_dirs_exist_but_zero_code_files(self):
        """目录在、但一个代码文件都没有 ⇒ 同样**不可判**。"""
        ws = self._ws()
        (ws / 'projects').mkdir(parents=True)
        (ws / 'projects' / 'README.md').write_text('# lb-task 协议说明\n')
        out = PROBE.find_protocol_client(str(ws))
        self.assertEqual(out['verdict'], 'UNKNOWN')
        self.assertEqual(out['scanned_files'], 0)
        self.assertIn('零个代码文件', out['detail'])

    def test_markdown_is_not_a_client(self):
        """**协议文档存在 ≠ 客户端实现存在** —— `.md` 不算客户端。"""
        ws = self._ws()
        (ws / 'projects').mkdir(parents=True)
        (ws / 'projects' / 'TASK-PROTOCOL.md').write_text('# lb-task/0.1 协议\n')
        (ws / 'projects' / 'x.py').write_text('y = 2\n')
        out = PROBE.find_protocol_client(str(ws))
        self.assertEqual(out['verdict'], 'NO_CLIENT')
        self.assertEqual(out['hits'], [])
        self.assertEqual(out['scanned_files'], 1)

    def test_mesh_dispatcher_is_not_the_lb_task_client(self):
        """**推广规则第三十六版**：`dispatcher.py` 找到了 ≠ 派工端可用。

        compute_mesh 的 dispatcher **根本不是** lb-task 的客户端 ——
        两者不是同一个协议。
        """
        ws = self._ws()
        d = ws / 'projects' / 'aetherforge' / 'packages' / 'mesh' / 'src' \
            / 'compute_mesh' / 'worker'
        d.mkdir(parents=True)
        (d / 'dispatcher.py').write_text(
            'class ProviderDispatcher:\n    protocol = "compute_mesh"\n')
        self.assertTrue(PROBE.find_dispatcher_code(str(ws)))
        out = PROBE.find_protocol_client(str(ws))
        self.assertEqual(out['verdict'], 'NO_CLIENT')
        self.assertEqual(out['hits'], [])

    def test_node_modules_is_skipped(self):
        ws = self._ws()
        nm = ws / 'projects' / 'app' / 'node_modules' / 'pkg'
        nm.mkdir(parents=True)
        (nm / 'client.js').write_text('const p = "lb-task";\n')
        (ws / 'projects' / 'app').mkdir(parents=True, exist_ok=True)
        (ws / 'projects' / 'app' / 'main.py').write_text('z = 3\n')
        out = PROBE.find_protocol_client(str(ws))
        self.assertEqual(out['scanned_files'], 1)
        self.assertEqual(out['hits'], [])
        self.assertEqual(out['verdict'], 'NO_CLIENT')


# ── 身份（token）覆盖 ─────────────────────────────────────────────────

class TestTokenCoverage(Fixture):
    """「派工端要的 token 在不在」—— **读不到 ≠ 没有**。

    ⚠ **只数文件名与存在性**，**绝不读内容**。
    """

    def _secrets(self, *names):
        d = self.repo / '.secrets'
        d.mkdir(parents=True, exist_ok=True)
        for n in names:
            (d / n).write_text('SECRET-VALUE-%s\n' % n)
        return d

    def _jobs_with_tokens(self, *names):
        body = '#!/bin/bash\n'
        for n in names:
            body += ('T=$(cut -d= -f2 "$BASE/.secrets/%s")\n' % n)
        self.write_jobs(body)

    def test_paired_when_required_tokens_present(self):
        self._jobs_with_tokens('worker-token-101', 'worker-token-102')
        self._secrets('worker-token-101', 'worker-token-102')
        out = PROBE.audit_token_coverage(str(self.repo))
        self.assertEqual(out['verdict'], 'PAIRED')
        self.assertEqual(out['required'],
                         ['worker-token-101', 'worker-token-102'])
        self.assertEqual(out['missing'], [])

    def test_missing_token_is_reported(self):
        self._jobs_with_tokens('worker-token-101', 'worker-token-102')
        self._secrets('worker-token-101')
        out = PROBE.audit_token_coverage(str(self.repo))
        self.assertEqual(out['verdict'], 'MISSING')
        self.assertEqual(out['missing'], ['worker-token-102'])

    def test_unknown_when_secrets_dir_missing(self):
        """**`.secrets/` 读不到 ⇒ 不可判** —— 报 `PAIRED` 是假绿。"""
        self._jobs_with_tokens('worker-token-101')
        out = PROBE.audit_token_coverage(str(self.repo))
        self.assertEqual(out['verdict'], 'UNKNOWN')
        self.assertNotEqual(out['verdict'], 'PAIRED')
        self.assertFalse(out['secrets_readable'])

    def test_unknown_when_dispatch_script_missing(self):
        """派工端脚本读不到 ⇒ 不知道它要哪些 token ⇒ **不可判**。"""
        self._secrets('worker-token-101')
        (self.repo / JOBS).unlink()
        out = PROBE.audit_token_coverage(str(self.repo))
        self.assertEqual(out['verdict'], 'UNKNOWN')
        self.assertFalse(out['dispatch_script_readable'])

    def test_no_token_required_is_not_paired(self):
        """脚本里一个 token 都不提 ⇒ 形态已变 ⇒ **不是**「token 都齐」。"""
        self._secrets('worker-token-101')
        out = PROBE.audit_token_coverage(str(self.repo))
        self.assertEqual(out['verdict'], 'NO_TOKEN_REQUIRED')
        self.assertEqual(out['required'], [])

    def test_pve_token_is_not_a_worker_token(self):
        """`pve-token` 是别的凭据 —— 混进来会把缺口算错。"""
        self._jobs_with_tokens('worker-token-101')
        self._secrets('worker-token-101', 'pve-token')
        out = PROBE.audit_token_coverage(str(self.repo))
        self.assertEqual(out['token_files'], ['worker-token-101'])
        self.assertEqual(out['verdict'], 'PAIRED')

    def test_fleet_token_gap_counts_fleet_size(self):
        self._jobs_with_tokens('worker-token-101', 'worker-token-102')
        self._secrets('worker-token-101', 'worker-token-102')
        out = PROBE.audit_token_coverage(str(self.repo), fleet_size=5)
        self.assertEqual(out['fleet_token_gap'], 3)

    def test_fleet_token_gap_counts_existing_tokens_not_required(self):
        """缺口按**已有的 token 个数**算 —— 不是按派工端**用掉的**个数。

        否则「多备了 1 个 token」会被算成「缺口更大」。
        """
        self._jobs_with_tokens('worker-token-101', 'worker-token-102')
        self._secrets('worker-token-101', 'worker-token-102',
                      'worker-token-201')
        out = PROBE.audit_token_coverage(str(self.repo), fleet_size=5)
        self.assertEqual(out['fleet_token_gap'], 2)

    def test_token_content_is_never_exposed(self):
        """**探针输出绝不出现密钥明文** —— 只数文件名与存在性。"""
        self._jobs_with_tokens('worker-token-101')
        self._secrets('worker-token-101')
        out = PROBE.audit_token_coverage(str(self.repo))
        blob = json.dumps(out, ensure_ascii=False)
        self.assertNotIn('SECRET-VALUE', blob)
        self.assertNotIn('SECRET', blob)

    def test_required_is_derived_from_source(self):
        """「要哪些 token」**从派工端源码推导** —— 不写死。"""
        self._jobs_with_tokens('worker-token-201')
        self._secrets('worker-token-201')
        out = PROBE.audit_token_coverage(str(self.repo))
        self.assertEqual(out['required'], ['worker-token-201'])
        self.assertEqual(out['verdict'], 'PAIRED')


# ── 新增两段的渲染 ────────────────────────────────────────────────────

class TestRenderNewSections(Fixture):
    def test_render_shows_client_and_token_lines(self):
        data = self.audit(mode='offline')
        text = PROBE.render(data)
        self.assertIn('客户端', text)
        self.assertIn('身份(token)', text)

    def test_render_reports_fleet_token_gap(self):
        self.write_jobs('#!/bin/bash\n'
                        'T=$(cut -d= -f2 "$BASE/.secrets/worker-token-101")\n')
        d = self.repo / '.secrets'
        d.mkdir(parents=True, exist_ok=True)
        (d / 'worker-token-101').write_text('x\n')
        data = self.audit(mode='offline')
        self.assertEqual(data['summary']['fleet_token_gap'], 4)
        self.assertIn('缺口', PROBE.render(data))

    def test_summary_protocol_client_is_tri_state(self):
        """不可判时 `protocol_client_exists` 必须是 **None**，不是 False。"""
        data = self.audit(mode='offline')
        self.assertIsNone(data['summary']['protocol_client_exists'])

    def test_summary_token_coverage_is_tri_state(self):
        data = self.audit(mode='offline')
        self.assertIn(data['summary']['token_coverage'],
                      ('UNKNOWN', 'NO_TOKEN_REQUIRED'))

    def test_render_does_not_claim_client_when_undecided(self):
        """不可判时**不许**渲染成「✓ 有客户端」—— 那是假绿。"""
        data = self.audit(mode='offline')
        text = PROBE.render(data)
        self.assertNotIn('✓ 讲', text)
        self.assertIn('不可判', text)

    def test_audit_exposes_protocol_client_and_token_coverage(self):
        """两段必须**真的**挂在输出上 —— 挂了空壳等于没挂。"""
        data = self.audit(mode='offline')
        self.assertIn('verdict', data['protocol_client'])
        self.assertIn('scanned_files', data['protocol_client'])
        self.assertIn('verdict', data['token_coverage'])
        self.assertIn('required', data['token_coverage'])


class TestMachineIdIdentity(Fixture):
    """machine-id 探测**必须用对 identity**（§5.39 实测订正）。

    ⚠ 早先那条「SSH 通道断」是**测法问题**：探针不指定 key ⇒ ssh 拿**默认 key**
    ⇒ `Permission denied` ⇒ 看起来像通道断了。
    实测：**用 `~/.ssh/id_ed25519_um870`（仅存 MBP）时，5 台的 machine-id 全部 READ**。
    """

    def test_default_identity_is_the_um870_key(self):
        self.assertEqual(PROBE.DEFAULT_IDENTITY, '~/.ssh/id_ed25519_um870')

    def test_identity_file_is_passed_to_ssh(self):
        key = self.repo / 'id_test'
        key.write_text('x', encoding='utf-8')
        seen = {}

        def fake_run(cmd, **kw):
            seen['cmd'] = cmd
            return {'status': 'OK', 'stdout': 'abc123\n', 'stderr': '',
                    'returncode': 0, 'ran': True}

        with patch.object(PROBE._br, 'run_bounded', fake_run):
            out = PROBE.probe_machine_id('192.168.77.21', identity=str(key))
        self.assertEqual(out['state'], 'READ')
        self.assertIn('-i', seen['cmd'])
        self.assertIn(str(key), seen['cmd'])

    def test_missing_identity_file_is_not_passed_to_ssh(self):
        """⚠ 文件不存在 ⇒ **不加 `-i`**（不因为「本机没这个 key」就报错）。"""
        seen = {}

        def fake_run(cmd, **kw):
            seen['cmd'] = cmd
            return {'status': 'OK', 'stdout': 'abc123\n', 'stderr': '',
                    'returncode': 0, 'ran': True}

        with patch.object(PROBE._br, 'run_bounded', fake_run):
            out = PROBE.probe_machine_id(
                '192.168.77.21', identity=str(self.repo / 'nope'))
        self.assertEqual(out['state'], 'READ')
        self.assertNotIn('-i', seen['cmd'])

    def test_audit_threads_the_identity_into_the_probe(self):
        """⚠ `audit()` 必须把 identity **透传**到 machine-id 探测。"""
        seen = {}

        def fake(ip, timeout=8, identity=None):
            seen['identity'] = identity
            return {'state': 'READ', 'machine_id': 'abc', 'detail': ''}

        with patch.object(PROBE, 'probe_machine_id', fake):
            self.fleet(probe_ssh=True, identity='/tmp/only-key')
        self.assertEqual(seen.get('identity'), '/tmp/only-key')

    def test_channel_closed_is_not_the_same_as_no_machine_id(self):
        """⚠ 通道断 ⇒ `CHANNEL_CLOSED`（**不是**「没有 machine-id」）。"""
        def fake_run(cmd, **kw):
            return {'status': 'FAILED', 'stdout': '',
                    'stderr': 'Permission denied (publickey,password).',
                    'returncode': 255, 'ran': True}

        with patch.object(PROBE._br, 'run_bounded', fake_run):
            out = PROBE.probe_machine_id('192.168.77.25')
        self.assertEqual(out['state'], 'CHANNEL_CLOSED')
        self.assertIsNone(out['machine_id'])



class TestMachineAnchors(Fixture):
    """机器锚点（§5.40）—— **逐机连线强度** ＋ **三方对账**。

    这组测试守的是本轮新立的四条判据：

      * **锚点表读不到 ⇒ 不可判**（不是「没有锚点」，更不是「0 条锚点」）
      * **矛盾判红、缺口不判红**（缺锚点是**缺口**，不是漂移）
      * **逐机连线只能走物理身份** —— `config/assets.json` **禁止**存 IPv4
        ⇒ 「按 IP 连线」这条路径**结构上不可达**，不能算逐机连线
      * **未锚定清单必须覆盖全表** —— 漏登记的机器就是**静默的缺口**
    """

    ANCHORS = 'config/machine-anchors.json'
    MID = 'aaaa1111222233334444555566667777'

    def write_minimal(self, asset_mid=None, fleet_mid=None, asset_domain='work_lab',
                      fleet_ref='intel-mini-01', fleet_ip='192.168.77.21',
                      asset_ids=('intel-mini-01',), fleet_names=('bot-01',),
                      extra_assets=()):
        """把两份注册表缩到**各一条**，好让每条判据只被一件事触发。"""
        assets = [{'asset_id': aid, 'kind': 'physical', 'domain': asset_domain,
                   'role': '单位实验网 Intel mini', 'authority_path': OPS,
                   'observed_specs': {'machine_id': self.MID if asset_mid is None
                                      else asset_mid},
                   'observed_at': '2026-10-23', 'reachability': 'UNKNOWN',
                   'collection_policy': 'skip_pending_authorization'}
                  for aid in asset_ids]
        assets.extend(extra_assets)
        self.write(ASSETS, json.dumps({'assets': assets}, ensure_ascii=False))
        fleet = [{'ip': fleet_ip, 'hostname': name, 'type': 'bot',
                  'role': 'idle', 'os_version': 'Debian 13',
                  'cpu_cores': 4, 'memory_gb': 16,
                  'machine_id': self.MID if fleet_mid is None else fleet_mid,
                  'asset_ref': fleet_ref}
                 for name in fleet_names]
        self.write(OPS, json.dumps({'bots_fleet': fleet}, ensure_ascii=False))

    def anchor(self, **kw):
        base = {'anchor_id': 'bot-01', 'asset_id': 'intel-mini-01',
                'fleet_name': 'bot-01', 'hostname': 'bot-01',
                'domain': 'work_lab',
                'endpoints': {'primary': '192.168.77.21'},
                'identity': {'kind': 'machine_id', 'value': self.MID}}
        base.update(kw)
        return base

    def write_anchors(self, anchors=None, not_anchored=None,
                      schema='work-agent.machine-anchors/v1', raw=None):
        if raw is not None:
            self.write(self.ANCHORS, raw)
            return
        body = {'schema_version': schema, 'updated_at': '2026-10-23',
                'measured_at': '2026-10-23',
                'anchors': anchors if anchors is not None else [self.anchor()]}
        if not_anchored is not None:
            body['not_anchored'] = not_anchored
        self.write(self.ANCHORS, json.dumps(body, ensure_ascii=False))

    def audit(self, anchors=None, not_anchored=None):
        self.write_anchors(anchors=anchors, not_anchored=not_anchored)
        assets = PROBE.load_asset_links(str(self.repo))
        fleet = PROBE.load_fleet_nodes(str(self.repo))
        return PROBE.audit_anchors(
            anchors if anchors is not None else [self.anchor()],
            fleet['nodes'], assets)

    # ── 装载 ──────────────────────────────────────────────────────────
    def test_anchor_table_readable_and_counted(self):
        self.write_anchors()
        out = PROBE.load_anchors(str(self.repo))
        self.assertEqual(out['state'], 'READ')
        self.assertEqual(out['count'], 1)

    def test_anchor_table_unreadable_is_unknown_not_zero(self):
        """⚠ 读不到 ≠ 0 条 —— **不可判**必须与「真的没有」分开。"""
        out = PROBE.load_anchors(str(self.repo))
        self.assertEqual(out['state'], 'UNREADABLE')
        self.assertIsNone(out['count'])

    def test_anchor_table_broken_json_is_read_error(self):
        self.write_anchors(raw='{ not json')
        out = PROBE.load_anchors(str(self.repo))
        self.assertEqual(out['state'], 'READ_ERROR')
        self.assertIsNone(out['count'])

    def test_anchor_table_unknown_schema_is_reported(self):
        self.write_anchors(schema='something-else/v9')
        out = PROBE.load_anchors(str(self.repo))
        self.assertEqual(out['state'], 'SCHEMA_UNKNOWN')
        self.assertIsNone(out['count'])

    def test_fleet_nodes_includes_nodes_and_bots_fleet(self):
        """⚠ 「认识的机器」＝ `nodes` ＋ `bots_fleet`（**两视图**，§5.39）。"""
        self.write(OPS, json.dumps({
            'nodes': [{'ip': '192.168.77.25', 'hostname': 'bot-05',
                       'type': 'infra', 'role': 'pbs'}],
            'bots_fleet': [{'ip': '192.168.77.21', 'hostname': 'bot-01',
                            'type': 'bot', 'role': 'idle'}]}))
        out = PROBE.load_fleet_nodes(str(self.repo))
        self.assertEqual(out['state'], 'READ')
        self.assertEqual(out['count'], 2)

    def test_unreadable_anchor_table_reports_one_gap_not_n(self):
        """⚠ 锚点表读不到 ⇒ 报**一条**「不可判」，**不刷 N 条**「没锚点」。"""
        self.write_minimal(fleet_names=('bot-01', 'bot-02', 'bot-03'))
        out = PROBE.audit(str(self.repo), 'offline')
        kinds = [g['kind'] for g in out['registry_gaps']]
        self.assertEqual(kinds.count('anchor_table_unreadable'), 1)
        self.assertNotIn('fleet_unanchored', kinds)

    # ── 逐机连线强度 ─────────────────────────────────────────────────
    def test_asset_link_is_per_machine_with_machine_id(self):
        self.write_minimal()
        self.assertEqual(PROBE.load_asset_links(str(self.repo))['link'],
                         'PER_MACHINE')

    def test_asset_link_is_pool_level_without_machine_id(self):
        self.write_assets()
        self.assertEqual(PROBE.load_asset_links(str(self.repo))['link'],
                         'POOL_LEVEL_ONLY')

    def test_asset_link_ignores_ip_because_registry_forbids_it(self):
        """⚠ IP 口径**结构上不可达**（`assets.json` 禁止 IPv4）⇒ 不能算逐机连线。"""
        self.write_assets(with_ip=True)
        self.assertEqual(PROBE.load_asset_links(str(self.repo))['link'],
                         'POOL_LEVEL_ONLY')

    # ── 三方对账：矛盾判红 ───────────────────────────────────────────
    def test_audit_detects_machine_id_conflict_with_assets(self):
        self.write_minimal(asset_mid='cccc0000222233334444555566667777')
        drift, _gaps, _rows = self.audit()
        self.assertIn('anchor_machine_id_conflict', {d['kind'] for d in drift})

    def test_audit_detects_machine_id_conflict_with_fleet(self):
        self.write_minimal(fleet_mid='dddd0000222233334444555566667777')
        drift, _gaps, _rows = self.audit()
        self.assertIn('fleet_machine_id_conflict', {d['kind'] for d in drift})

    def test_audit_detects_domain_conflict(self):
        self.write_minimal(asset_domain='home')
        drift, _gaps, _rows = self.audit()
        self.assertIn('anchor_domain_conflict', {d['kind'] for d in drift})

    def test_audit_detects_endpoint_conflict(self):
        self.write_minimal(fleet_ip='192.168.77.99')
        drift, _gaps, _rows = self.audit()
        self.assertIn('anchor_endpoint_conflict', {d['kind'] for d in drift})

    def test_audit_detects_asset_ref_conflict(self):
        self.write_minimal(fleet_ref='intel-mini-02')
        drift, _gaps, _rows = self.audit()
        self.assertIn('fleet_asset_ref_conflict', {d['kind'] for d in drift})

    def test_audit_detects_missing_asset(self):
        self.write_minimal(asset_ids=())
        drift, _gaps, _rows = self.audit()
        self.assertIn('anchor_asset_missing', {d['kind'] for d in drift})

    def test_audit_detects_missing_fleet_entry(self):
        self.write_minimal(fleet_names=())
        drift, _gaps, _rows = self.audit()
        self.assertIn('anchor_fleet_missing', {d['kind'] for d in drift})

    def test_audit_detects_two_machines_sharing_one_identity(self):
        """⚠ 两台机器共用一个物理身份 ⇒ **必判红**（锚点表自己就自相矛盾）。"""
        anchors = [self.anchor(),
                   self.anchor(anchor_id='bot-02', asset_id='intel-mini-02',
                               fleet_name='bot-02', hostname='bot-02')]
        drift, _gaps, _rows = self.audit(anchors=anchors)
        self.assertIn('duplicate_machine_identity', {d['kind'] for d in drift})

    def test_audit_detects_duplicate_anchor_id(self):
        anchors = [self.anchor(), self.anchor(identity={
            'kind': 'machine_id', 'value': 'eeee1111222233334444555566667777'})]
        drift, _gaps, _rows = self.audit(anchors=anchors)
        self.assertIn('duplicate_anchor_id', {d['kind'] for d in drift})

    # ── 三方对账：缺口只报告 ─────────────────────────────────────────
    def test_fleet_machine_without_anchor_is_gap_not_drift(self):
        self.write_minimal(fleet_names=('bot-01', 'bot-02'))
        anchors = [self.anchor()]
        drift, gaps, _rows = self.audit(anchors=anchors)
        self.assertEqual(drift, [])
        self.assertIn('fleet_unanchored', {g['kind'] for g in gaps})

    def test_anchor_without_identity_is_gap_not_drift(self):
        self.write_minimal()
        anchors = [self.anchor(identity=None)]
        drift, gaps, _rows = self.audit(anchors=anchors)
        self.assertEqual(drift, [])
        self.assertIn('anchor_without_identity', {g['kind'] for g in gaps})

    def test_unanchored_asset_must_be_declared(self):
        """⚠ 未锚定的资产**必须**进 `not_anchored` 清单 ⇒ 否则是静默缺口。"""
        self.write_minimal(extra_assets=[{
            'asset_id': 'nas', 'kind': 'physical', 'domain': 'home',
            'role': '存储', 'authority_path': 'reports/HOME-INVENTORY.md',
            'observed_specs': {}, 'observed_at': None,
            'reachability': 'UNKNOWN',
            'collection_policy': 'skip_pending_authorization'}])
        self.write_anchors()
        out = PROBE.audit(str(self.repo), 'offline')
        kinds = {g['kind'] for g in out['registry_gaps']}
        self.assertIn('unanchored_not_declared', kinds)

    def test_declared_unanchored_asset_is_not_a_gap(self):
        self.write_minimal(extra_assets=[{
            'asset_id': 'nas', 'kind': 'physical', 'domain': 'home',
            'role': '存储', 'authority_path': 'reports/HOME-INVENTORY.md',
            'observed_specs': {}, 'observed_at': None,
            'reachability': 'UNKNOWN',
            'collection_policy': 'skip_pending_authorization'}])
        self.write_anchors(not_anchored=[{'asset_ids': ['nas'],
                                          'reason': '只开放 Web/SMB'}])
        out = PROBE.audit(str(self.repo), 'offline')
        kinds = {g['kind'] for g in out['registry_gaps']}
        self.assertNotIn('unanchored_not_declared', kinds)

    def test_audit_surfaces_anchor_reading_in_summary(self):
        self.write_minimal()
        self.write_anchors()
        out = PROBE.audit(str(self.repo), 'offline')
        s = out['summary']
        self.assertEqual(s['anchors_state'], 'READ')
        self.assertEqual(s['anchors_declared'], 1)
        self.assertEqual(s['anchors_conflict'], 0)
        self.assertEqual(out['machine_anchors']['state'], 'READ')


class TestRealRepoAnchors(unittest.TestCase):
    """**本仓自身**的锚点表必须自洽 —— 这条不是夹具，是真的跑一遍。"""

    def setUp(self):
        self.assets = PROBE.load_asset_links(str(ROOT))
        self.fleet = PROBE.load_fleet_nodes(str(ROOT))
        self.anchors = PROBE.load_anchors(str(ROOT))

    def test_real_anchor_table_is_readable(self):
        self.assertEqual(self.anchors['state'], 'READ')
        self.assertGreaterEqual(self.anchors['count'], 11)

    def test_real_anchor_table_has_no_drift(self):
        """⚠ 本仓三份声明（锚点 / 资产注册表 / 权威清单）**必须互相对得上**。"""
        drift, gaps, rows = PROBE.audit_anchors(self.anchors['anchors'],
                                                 self.fleet['nodes'],
                                                 self.assets)
        self.assertEqual([d['detail'] for d in drift], [])
        self.assertEqual([g['detail'] for g in gaps], [])
        self.assertTrue(all(r['verdict'] == 'CONSISTENT' for r in rows))

    def test_real_every_fleet_machine_has_a_machine_id(self):
        """⚠ 权威清单里**每台**机器都要钉住物理身份（否则它只是 IP）。"""
        for node in self.fleet['nodes']:
            self.assertTrue(node.get('machine_id'),
                            '缺 machine_id: %s' % node.get('hostname'))
            self.assertTrue(node.get('asset_ref'),
                            '缺 asset_ref: %s' % node.get('hostname'))

    def test_real_identities_are_unique(self):
        seen = {}
        for a in self.anchors['anchors']:
            value = (a.get('identity') or {}).get('value')
            self.assertTrue(value, '锚点缺物理身份: %s' % a.get('anchor_id'))
            self.assertNotIn(value, seen,
                             '物理身份重复: %s / %s' % (seen.get(value),
                                                      a.get('anchor_id')))
            seen[value] = a.get('anchor_id')

    def test_real_asset_link_is_per_machine(self):
        self.assertEqual(self.assets['link'], 'PER_MACHINE')


if __name__ == '__main__':
    unittest.main()


class IdleDeclaredBotsTests(Fixture):
    """⚠⚠⚥⚠▣⚠▣ **§5.86：「闲置算力」那行的可复现折计数**。

    ⚠⚠⚥ **为什么要有这一层** —— §7「闲置算力」原先写的是**散文**
    （「16 核 / 64 GiB · load 0.00–0.16」）⇒ ⇒ **那是时变的** ⇒ ⇒ **接不上机检**
    ⇒ ⇒ ✅ **口径收窄成【池里声明了、但没有任何派工目标点名的 bot 数】** ——
    ⚠ **纯本地事实**（`ops_config.json` ＋ `daily_jobs.sh`）⇒ ⇒ **离线也能算**。
    """

    def test_a_bot_named_by_two_targets_is_counted_once(self):
        """⚠⚠⚥ **必须按【去重后的 IP 集合】算** —— ⚠ **按目标数算会多减**。

        ⚠ **这个错在真仓上今天是【看不见的】**（真仓一个 bot 都没被点名 ⇒ 两种算法同值）
        ⇒ ⇒ ⚠ **所以它只能靠合成夹具钉住**（否则它会一直躺着，直到有人在真仓上点名一个 bot）。
        """
        self.write_jobs('#!/bin/bash\n'
                        'W101="http://192.168.77.21:8080"\n'
                        'W102="http://192.168.77.21:8080"\n'
                        'submit "$W101" ...\n')
        out = PROBE.audit(str(self.repo), mode='offline')
        s = out.get('summary') or {}
        self.assertEqual(
            s.get('targeted_declared_bots'), 1,
            '⚠ **同一个 bot 被两个目标点名 ⇒ 只能算 1 台**'
            '（⚠ **按目标数算会算成 2 台 ⇒ 闲置数会多减一台**）')
        self.assertEqual(
            s.get('idle_declared_bots'), 4,
            '⚠ **闲置数 = 声明 %d 台 − 被点名 1 台**'
            % (s.get('bots_declared') or 0))

    def test_no_bot_is_named_means_every_declared_bot_is_idle(self):
        """⚠ **真仓今天就是这个形状**（派工目标里 0 个 bot）⇒ ⇒ **闲置 = 全部**。"""
        out = PROBE.audit(str(self.repo), mode='offline')
        s = out.get('summary') or {}
        self.assertEqual(s.get('targeted_declared_bots'), 0)
        self.assertEqual(s.get('idle_declared_bots'),
                         s.get('bots_declared'),
                         '⚠ **没有任何目标点名 ⇒ 闲置 = 声明的全部**')

    def test_the_count_is_a_summary_field_and_not_only_in_the_report(self):
        """⚠⚠⚥ **§5.83：清单型判据要先折成计数** ⇒ ⇒ **它必须在 `summary` 里**，
        ⚠ **而不许只存在于渲染出来的那行字里**（⚠ **渲染是人读的，机检读不到**）。"""
        out = PROBE.audit(str(self.repo), mode='offline')
        self.assertIn('idle_declared_bots', out.get('summary') or {})
        self.assertIn('targeted_declared_bots', out.get('summary') or {})

    def test_the_probe_claims_the_idle_count_in_its_whitelist(self):
        """⚠⚠⚥ **§7 ⑪：声明路径必须被某个探针认领** ⇒ ⇒ ⚠ **本探针得认领它**。"""
        self.assertIn('bot_pool.idle_declared_bots',
                      getattr(PROBE, 'DECLARED_METRICS', None) or {})
        self.assertEqual(
            PROBE.DECLARED_METRICS['bot_pool.idle_declared_bots'],
            ('summary', 'idle_declared_bots'),
            '⚠ **白名单必须指向真的那个字段** ⇒ ⇒ **声明核的是这一格**')

    def test_the_report_shows_the_idle_line(self):
        """⚠⚠⚥ **报告层也得看得见**（⚠ **只进 `summary` 不进报告 ⇒ 没人会看到**）。"""
        out = PROBE.audit(str(self.repo), mode='offline')
        text = PROBE.render(out)
        self.assertIn('闲置（声明了但没被派工目标点名）', text,
                      '⚠ **报告里没有「闲置」那一行** ⇒ ⇒ **读者看不到这个数**')
        self.assertRegex(text, r'闲置（声明了但没被派工目标点名）: \*\*\d+\*\* 台')

    def test_the_idle_count_does_not_depend_on_any_remote_reading(self):
        """⚠⚠⚥ **离线也能算** ⇒ ⇒ **它是纯本地事实**（⚠ **不然 CI 上就是恒红**）。"""
        out = PROBE.audit(str(self.repo), mode='offline')
        s = out.get('summary') or {}
        self.assertEqual(out.get('measured'), False,
                         '⚠ **离线模式不许发任何网络请求**')
        self.assertIsInstance(s.get('idle_declared_bots'), int)
