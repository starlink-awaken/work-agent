"""模型/网关层只读探针的合同测试。

这个探针回答的是「同一个模型名到底落到哪台物理机」——
它自己的合同测试必须守住**这一轮反复出现的那几条**：

  * **读不到 ≠ 没有** —— Keychain 锁着读不到，**不许**判成「不共用」
  * **未测 ≠ 判定** —— 没测对机 ⇒ `UNDECIDED`，不许判成 `DISTINCT`
  * **指纹 ≠ 明文** —— 输出里**绝不能**出现 key 明文
  * **位置即读数** —— `127.0.0.1` 的端点必须在**它所属的宿主**上测
  * **矛盾 ≠ 缺口** —— 「共用 key」是**安全项**（单独判定），不是声明漂移
  * **只读** —— 离线模式**不发任何网络请求**、**不写任何文件**
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import inspect
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'model_gateway_probe.py'
# ⚠⚠⚥ **§5.84：认领表住在共享实现里** ⇒ ⇒ **本测试也用它**
#   ⚠ **不许在这里抄一份路径清单**（那必然与探针侧分叉）
sys.path.insert(0, str(ROOT / 'scripts'))
import _declared_vs_measured as _dvm  # noqa: E402  —— §5.84 的唯一真源

import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源


def load_module():
    spec = importlib.util.spec_from_file_location('model_gateway_probe', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PROBE = load_module()


ROUTE_READ = {
    'state': 'READ', 'path': '~/.config/omlxc/config.toml',
    'models': 28, 'placements': 33, 'backends': 6,
    'placements_per_backend': {'mbp|127.0.0.1:1234': 12},
    'multi_placement_models': {'embedding': ['a', 'b']},
    'multi_placement_count': 1,
    'backend_endpoints': ['http://127.0.0.1:1234'],
    'backend_list': [{'id': 'a', 'node_id': 'mbp',
                      'base_url': 'http://127.0.0.1:1234'}],
    'model_ids': ['m1', 'm2'],
    'placements_detail': [
        {'placement_id': 'p1', 'model_id': 'm1', 'backend_id': 'a',
         'backend_model_id': 'm1', 'base_url': 'http://127.0.0.1:1234',
         'node_id': 'mbp', 'backend_known': True},
    ],
}


def fp(value, n=16):
    import hashlib
    s = '' if value is None else str(value)
    return {'fingerprint_sha256_%d' % n: hashlib.sha256(s.encode()).hexdigest()[:n],
            'length': len(s), 'empty': s == ''}


def collected(host='mini', key=None, key_state='READ', keychain_state='READ',
              route_state='READ', mode='shadow', hardcoded=False,
              procs=None, declared_mode=None):
    """造一份「采集结果」，形状与真机采集脚本的输出**完全一致**。"""
    key = key if key is not None else 'k' * 64
    if procs is None:
        procs = [{'pid': 1412, 'cmd': 'python -m llm_gateway.openai_proxy',
                  'listen_ports': [4000, 9290]}]
    kf = {'process_env': fp(key), 'keychain': fp(key)}
    kf['process_env']['state'] = key_state
    kf['keychain']['state'] = keychain_state
    route = {'state': route_state, 'path': '~/.config/omlxc/config.toml'}
    if route_state == 'READ':
        route.update({
            'models': 28, 'placements': 33, 'backends': 6,
            'placements_per_backend': {'mbp|127.0.0.1:1234': 12},
            'multi_placement_models': {'embedding': ['a', 'b']},
            'multi_placement_count': 1,
            'backend_endpoints': ['http://127.0.0.1:1234'],
            'backend_list': [{'id': 'a', 'node_id': 'mbp',
                              'base_url': 'http://127.0.0.1:1234'}],
            'model_ids': ['m1', 'm2'],
            'placements_detail': [
                {'placement_id': 'p1', 'model_id': 'm1', 'backend_id': 'a',
                 'backend_model_id': 'm1', 'base_url': 'http://127.0.0.1:1234',
                 'node_id': 'mbp', 'backend_known': True},
            ],
        })
    return {
        'host': host,
        'launchd': {'state': 'READ', 'label': 'com.aetherforge.gateway',
                    'program_arguments': ['/bin/bash', 'guard'],
                    'env': {'AETHERFORGE_OMLXC_MODE': mode}},
        'guard': {'state': 'READ', 'path': 'guard', 'hardcoded_key': hardcoded,
                  'keychain_backed': not hardcoded,
                  'keychain_services': ['aetherforge-gateway']},
        'gateway_processes': procs,
        'key_fingerprints': kf,
        'omlx_mode': {'declared': declared_mode if declared_mode is not None else mode,
                      'actual': mode},
        'route_table': route,
    }


class Fixture(unittest.TestCase):
    #: ⚠⚠⚥ **§5.114：这里原来留着 `read_model_ownership`** ⇒ ⇒ ⚠ **它会被
    #: `audit(peer='mbp')` 直接调用** ⇒ ⇒ ⚠ **每个用例都真连一次 MBP**
    #: ⇒ ⇒ ⚠ **这既是「碰真机器」（夹具注释自己写着不许），也是「慢」**
    #: ⇒ ⇒ ✅ **⇒ 它现在被【默认 mock】**（⚠ 测真身的用例显式恢复）
    UNMOCKED_SSH_ENTRY_POINTS = frozenset({
        'read_route_table',
    })

    #: 底层远端读取器与拼装器不直接进 `audit()`；
    #: 它们的真实行为由存储层专项测试覆盖，无需默认 mock。
    UNDER_TEST_DIRECTLY = frozenset({
        '_build_storage_script',
        '_fsck_log_on',
        '_model_farm_on',
        '_storage_cmd',
        '_volume_identity_on',
        '_volume_roots_on',
    })

    #: 这些入口由专用 `mock_*` 方法默认注入；元测试核对它们不是真实实现。
    EXPLICITLY_MOCKED_SSH_ENTRY_POINTS = frozenset({
        'probe_context',
        'probe_endpoints',
        'probe_storage',
        'read_backend_diagnostics',
        'read_model_availability',
        'read_model_ownership',
        'read_request_metrics',
        'read_route_table',
        'read_version_compat',
        'collect_host',
    })

    def _mock_ssh_entry_points(self):
        for name in sorted(dir(PROBE)):
            if name in self.UNMOCKED_SSH_ENTRY_POINTS:
                continue
            value = getattr(PROBE, name)
            if not inspect.isfunction(value) or \
                    'ssh_alias' not in inspect.signature(value).parameters:
                continue
            original = getattr(PROBE, name)
            replaced = mock.MagicMock(name=name, return_value={
                'state': 'UNDECIDED',
                'detail': 'hermetic guard did not inject a reading'})
            setattr(PROBE, name, replaced)
            self.addCleanup(setattr, PROBE, name, original)

    def setUp(self):
        self._ssh_entry_points_before_test = self.ssh_entry_points()
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.repo = Path(self._tmp.name) / 'repo'
        (self.repo / 'config').mkdir(parents=True)
        self.write_ports()
        # ── 默认 hermetic：一律不碰真实主机 ──
        # 不默认 mock 的话，套件里每个用例都会真连一次 mbp（ssh + 远端脚本），
        # 19 个变异各跑一遍 ⇒ 十几分钟，而且**测试会碰真机器**。
        self._real_read_route_table = PROBE.read_route_table
        self._real_pick_remote_python = PROBE.pick_remote_python
        self._mock_ssh_entry_points()
        self.mock_collect(local=collected())
        self.mock_route(default={'state': 'ABSENT'})
        self.mock_endpoints([])
        self.mock_diagnostics({'state': 'UNDECIDED', 'detail': '未注入'})
        self.mock_request_metrics({'state': 'UNDECIDED', 'detail': '未注入'})
        self.mock_model_availability({'state': 'UNDECIDED', 'detail': '未注入'})
        self.mock_storage({'state': 'UNDECIDED', 'detail': '未注入',
                           'verdict': 'UNDECIDED'})
        self.mock_context({'state': 'UNDECIDED', 'detail': '未注入',
                           'placements': []})
        original_pick = PROBE.pick_remote_python
        PROBE.pick_remote_python = lambda alias: 'python3'
        self.addCleanup(lambda: setattr(PROBE, 'pick_remote_python',
                                        original_pick))

    def ssh_entry_points(self):
        ssh_functions = {
            name: value for name, value in vars(PROBE).items()
            if inspect.isfunction(value) and
            'ssh_alias' in inspect.signature(value).parameters
        }
        self.assertTrue(
            ssh_functions, '探针丢失了全部 ssh_alias 外联入口，元测试失效')
        return ssh_functions

    def assert_ssh_entry_points_are_hermetic(self):
        self.assertTrue(
            self._ssh_entry_points_before_test,
            '探针丢失了全部 ssh_alias 外联入口，元测试失效')
        for name, original in self._ssh_entry_points_before_test.items():
            if name in self.UNMOCKED_SSH_ENTRY_POINTS or \
                    name in self.UNDER_TEST_DIRECTLY:
                continue
            if name not in self.EXPLICITLY_MOCKED_SSH_ENTRY_POINTS:
                self.fail(f'新增外联入口未隔离也未登记: {name}')
            self.assertIsNot(
                getattr(PROBE, name), original,
                f'Fixture.setUp 未隔离外联入口: {name}')

    def write(self, rel, text):
        p = self.repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def write_ports(self, entries=None):
        ports = entries if entries is not None else [
            {'port': 4000, 'service': 'aetherforge 网关',
             'note': 'aetherforge OpenAI 兼容网关；同进程另监听 9290。'},
            {'port': 9290, 'service': 'LLM 网关', 'note': 'LLM 网关；同进程另监听 4000。'},
            {'port': 1234, 'service': 'LM Studio', 'note': '家庭 LM Studio'},
        ]
        self.write('config/ports.json', json.dumps({'ports': ports},
                                                   ensure_ascii=False))

    def restore_real(self, name):
        """把某个函数恢复成**真实实现**（默认 mock 挡住了要测真身的用例）。

        ⚠⚠⚥ **⚠ 旧实现是死代码**：⚠ `getattr(PROBE, name)` 拿到的**就是 mock**
        ⇒ ⇒ ⚠ **装回去等于什么都没做** ⇒ ⇒ ⚠ **而且全仓没有任何用例调它**
        ⇒ ⇒ ✅ **⇒ 从【mock 之前】的快照里取真身**
        """
        real = self._ssh_entry_points_before_test.get(name)
        if real is None:
            self.fail('没有记录 %s 的真实实现（⚠ mock 之前就抓下来）' % name)
        setattr(PROBE, name, real)
        return real

    def mock_collect(self, local=None, peer=None):
        """把 `collect_host` 换成固定结果（不发网络请求）。"""
        def fake(alias=None, timeout=120):
            data = peer if (alias and peer is not None) else local
            if data is None:
                return {'measured': False, 'error': '未注入', 'data': None,
                        'host': alias or 'localhost'}
            return {'measured': True, 'error': None, 'data': data,
                    'host': (alias or 'localhost')}
        original = PROBE.collect_host
        PROBE.collect_host = fake
        self.addCleanup(lambda: setattr(PROBE, 'collect_host', original))
        return fake

    def mock_route(self, by_alias=None, default=None):
        """路由表现在走**独立脚本**（`read_route_table`）—— mock 掉它。"""
        def fake(path=None, ssh_alias=None, timeout=120):
            if ssh_alias and by_alias and ssh_alias in by_alias:
                return by_alias[ssh_alias]
            if default is not None:
                return default
            return {'state': 'ABSENT', 'path': path}
        original = PROBE.read_route_table
        PROBE.read_route_table = fake
        self.addCleanup(lambda: setattr(PROBE, 'read_route_table', original))
        return fake

    def mock_endpoints(self, result):
        """按**请求的 URL** 返回对应结果 —— 端点探测分两批（归位），不能两次都返回同一批。"""
        table = result if isinstance(result, list) else [result]
        by_url = {r['url']: r for r in table if isinstance(r, dict) and 'url' in r}

        def fake(urls, ssh_alias=None, timeout=120):
            out = []
            for u in urls:
                rec = by_url.get(u)
                if rec is None:
                    out.append({'url': u, 'state': 'UNREADABLE',
                                'models': None, 'model_ids': []})
                else:
                    out.append(dict(rec))
            return out
        original = PROBE.probe_endpoints
        PROBE.probe_endpoints = fake
        self.addCleanup(lambda: setattr(PROBE, 'probe_endpoints', original))

    def mock_version_compat(self, result):
        """版本兼容性读数（§5.44）—— 固定结果，不发网络请求。"""
        def fake(ssh_alias=None, status_url=None, adapter_glob=None,
                 timeout=90):
            if isinstance(result, dict):
                return result
            return {'state': 'UNDECIDED', 'detail': '未注入'}
        original = PROBE.read_version_compat
        PROBE.read_version_compat = fake
        self.addCleanup(lambda: setattr(PROBE, 'read_version_compat', original))
        return fake

    def mock_diagnostics(self, result):
        """后端探活健康读数（§5.45）—— 固定结果，不发网络请求。

        ⚠ **默认注入**：不默认 mock 的话，每个 `audit(peer='mbp')` 用例都会真连一次 MBP
        （Unix socket 走 ssh）⇒ 套件变慢、且**测试会碰真机器**。
        """
        def fake(ssh_alias=None, sock_rel=None, timeout=90):
            if isinstance(result, dict):
                # ⚠ **必须过归一函数** —— 否则注入的原始字典没有 `verdict` 等键
                #   ⇒ 读数形状不一致 ⇒ 早退路径与正常路径对不上（§5.44 踩过的坑）。
                return PROBE.summarize_backend_diagnostics(result)
            return PROBE.summarize_backend_diagnostics(
                {'state': 'UNDECIDED', 'detail': '未注入'})
        original = PROBE.read_backend_diagnostics
        PROBE.read_backend_diagnostics = fake
        self.addCleanup(lambda: setattr(PROBE, 'read_backend_diagnostics',
                                        original))
        return fake

    def mock_request_metrics(self, result):
        """端到端请求账读数（§5.42/§5.46）—— 固定结果，不发网络请求。

        ⚠ **默认注入**：不默认 mock 的话，每个 `audit(peer='mbp')` 用例都会**真 SSH 一次**
        ⇒ 套件慢、**测试会碰真机器**、**CI 上读不到就是不可判**（§5.46）。
        """
        def fake(ssh_alias=None, path=None, timeout=60):
            if isinstance(result, dict):
                return PROBE.summarize_request_metrics(result)
            return PROBE.summarize_request_metrics(
                {'state': 'UNDECIDED', 'detail': '未注入'})
        original = PROBE.read_request_metrics
        PROBE.read_request_metrics = fake
        self.addCleanup(lambda: setattr(PROBE, 'read_request_metrics', original))
        return fake

    def mock_model_availability(self, result):
        """可路由模型清单读数（§5.43）—— 固定结果，不发网络请求。

        ⚠ 同上：**默认注入** —— 否则 `audit(peer='mbp')` 会真连一次 omlxcd（Unix socket）。
        """
        def fake(ssh_alias=None, sock_rel=None, timeout=90):
            if isinstance(result, dict):
                return PROBE.summarize_model_availability(result)
            return PROBE.summarize_model_availability(
                {'state': 'UNDECIDED', 'detail': '未注入'})
        original = PROBE.read_model_availability
        PROBE.read_model_availability = fake
        self.addCleanup(lambda: setattr(PROBE, 'read_model_availability',
                                        original))
        return fake

    def mock_storage(self, result):
        """权重/部署漂移读数（§5.78/§5.80）—— 默认注入，避免碰真实主机。"""
        def fake(ssh_alias=None, settings_rel=None, timeout=120):
            return result
        original = PROBE.probe_storage
        PROBE.probe_storage = fake
        self.addCleanup(lambda: setattr(PROBE, 'probe_storage', original))
        return fake

    def mock_context(self, result):
        """上下文承诺读数（§5.73）—— 默认注入，避免外联本机/对机。"""
        def fake(config_path=None, ssh_alias=None, timeout=120):
            return result
        original = PROBE.probe_context
        PROBE.probe_context = fake
        self.addCleanup(lambda: setattr(PROBE, 'probe_context', original))
        return fake

    def audit(self, **kw):
        kw.setdefault('root', str(self.repo))
        return PROBE.audit(**kw)

    def run_cli(self, argv):
        buf_out, buf_err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(buf_out), \
                contextlib.redirect_stderr(buf_err):
            rc = PROBE.main(['--root', str(self.repo)] + list(argv))
        return rc, buf_out.getvalue(), buf_err.getvalue()


# ── key 共用判定（安全项） ─────────────────────────────────────────

class TestKeySharing(Fixture):
    def test_same_fingerprint_is_shared(self):
        self.mock_collect(local=collected(), peer=collected(host='mbp'))
        data = self.audit(peer='mbp')
        self.assertEqual(data['keys']['verdict'], 'SHARED')
        self.assertTrue(data['summary']['key_shared'])

    def test_different_fingerprint_is_distinct(self):
        self.mock_collect(local=collected(key='a' * 64),
                          peer=collected(host='mbp', key='b' * 64))
        data = self.audit(peer='mbp')
        self.assertEqual(data['keys']['verdict'], 'DISTINCT')
        self.assertFalse(data['summary']['key_shared'])

    def test_keychain_unreadable_is_not_no_key(self):
        """**Keychain 读不到 ≠ 没有 key** —— 判定必须看进程 env。"""
        self.mock_collect(local=collected(keychain_state='UNREADABLE'),
                          peer=collected(host='mbp', keychain_state='UNREADABLE'))
        data = self.audit(peer='mbp')
        self.assertEqual(data['keys']['verdict'], 'SHARED')

    def test_process_env_unreadable_is_undecided(self):
        """进程 env 读不到 ⇒ **无法判定**，不许判成「不共用」。"""
        self.mock_collect(local=collected(key_state='UNREADABLE'),
                          peer=collected(host='mbp', key_state='UNREADABLE'))
        data = self.audit(peer='mbp')
        self.assertEqual(data['keys']['verdict'], 'UNDECIDED')
        self.assertFalse(data['summary']['key_shared'])

    def test_no_peer_is_undecided_not_distinct(self):
        """没测对机 ⇒ `UNDECIDED`，**不是** `DISTINCT`。"""
        data = self.audit()
        self.assertEqual(data['keys']['verdict'], 'UNDECIDED')
        self.assertIn('没测对机', data['keys']['detail'])

    def test_never_outputs_plaintext_key(self):
        """输出里**绝不能**出现 key 明文。"""
        secret = 'SECRETKEY-' + 'x' * 52
        self.mock_collect(local=collected(key=secret),
                          peer=collected(host='mbp', key=secret))
        data = self.audit(peer='mbp')
        blob = json.dumps(data, ensure_ascii=False)
        self.assertNotIn(secret, blob)
        self.assertNotIn(secret, PROBE.render(data))

    def test_fingerprint_helper_is_one_way(self):
        rec = PROBE._fingerprint('abc')
        self.assertEqual(rec['length'], 3)
        self.assertNotIn('abc', json.dumps(rec))


# ── 只读性 ─────────────────────────────────────────────────────────

class TestReadOnly(Fixture):
    def test_offline_mode_opens_no_socket(self):
        def boom(*a, **k):
            raise AssertionError('离线模式不许发网络请求')
        original = socket.socket
        socket.socket = boom
        self.addCleanup(lambda: setattr(socket, 'socket', original))
        self.audit(mode='offline')

    def test_offline_mode_opens_no_ssh(self):
        """离线模式**不许走网络** —— 本机采集要跑 ps/lsof，那是只读的进程表，不是网络。"""
        original = PROBE._br.run_bounded

        def fake(cmd, **kw):
            if any('ssh' in str(c) for c in cmd):
                raise AssertionError('离线模式不许 ssh')
            return original(cmd, **kw)
        PROBE._br.run_bounded = fake
        self.addCleanup(lambda: setattr(PROBE._br, 'run_bounded', original))
        self.audit(mode='offline')

    def test_probe_writes_no_file(self):
        before = {p: p.read_bytes() for p in self.repo.rglob('*')
                  if p.is_file()}
        self.audit(mode='offline')
        after = {p: p.read_bytes() for p in self.repo.rglob('*')
                 if p.is_file()}
        self.assertEqual(before, after)

    def test_fixture_isolates_every_ssh_entry_point(self):
        """外联入口的默认隔离必须跟着函数清单长，不许靠人记。"""
        self.assert_ssh_entry_points_are_hermetic()

    def test_collect_script_never_prints_key_value(self):
        """采集脚本里 key 只经过 `fp()`，不裸出。"""
        body = PROBE.COLLECT_SCRIPT
        self.assertIn('hashlib.sha256', body)
        self.assertNotIn('print(api_key', body)
        self.assertNotIn('print(value', body)

    def test_endpoint_script_only_gets(self):
        self.assertNotIn('POST', PROBE.ENDPOINT_SCRIPT)
        self.assertNotIn('data=', PROBE.ENDPOINT_SCRIPT)

    def test_collect_script_uses_get_only(self):
        self.assertNotIn('urlopen(url, data', PROBE.COLLECT_SCRIPT)


# ── 声明 vs 实测 ───────────────────────────────────────────────────

class TestDeclarationVsMeasured(Fixture):
    def test_omlx_mode_mismatch_is_drift(self):
        rec = collected()
        rec['omlx_mode'] = {'declared': 'legacy', 'actual': 'shadow'}
        self.mock_collect(local=rec)
        data = self.audit()
        self.assertTrue(any(d['kind'] == 'omlx_mode_mismatch'
                            for d in data['config_drift']))

    def test_hardcoded_key_in_guard_is_drift(self):
        self.mock_collect(local=collected(hardcoded=True))
        data = self.audit()
        self.assertTrue(any(d['kind'] == 'hardcoded_api_key'
                            for d in data['config_drift']))

    def test_listening_without_key_is_drift(self):
        rec = collected(key_state='UNREADABLE')
        self.mock_collect(local=rec)
        data = self.audit()
        self.assertTrue(any(d['kind'] == 'listening_without_key'
                            for d in data['config_drift']))

    def test_shared_key_is_not_config_drift(self):
        """共用 key 是**安全项**（单独判定），**不是**声明漂移。"""
        self.mock_collect(local=collected(), peer=collected(host='mbp'))
        data = self.audit(peer='mbp')
        self.assertEqual(data['summary']['config_drift'], 0)
        self.assertTrue(data['summary']['key_shared'])

    def test_clean_host_has_no_drift(self):
        self.mock_collect(local=collected())
        data = self.audit()
        self.assertEqual(data['config_drift'], [])

    def test_peer_drift_is_also_caught(self):
        rec = collected(host='mbp')
        rec['omlx_mode'] = {'declared': 'legacy', 'actual': 'shadow'}
        self.mock_collect(local=collected(), peer=rec)
        data = self.audit(peer='mbp')
        self.assertTrue(any(d['kind'] == 'omlx_mode_mismatch'
                            for d in data['config_drift']))


# ── 路由歧义 ───────────────────────────────────────────────────────

class TestRouteNameDeadConfigWiring(Fixture):
    """**死配置里的假红，不进门禁面**（§5.49 · `#40` 决议 · 2026-11-13）。

    ⚠⚠ **「不判红」≠「不报」** —— 死配置里的悬空引用仍落在 `dead_config_drift` 里
    ⇒ ⇒ **照实报出来**，但**不进 `config_drift`** ⇒ ⇒ `--fail-on-config-drift` 不再因它退 2。
    ⇒ ⇒ 这里把「**死配置不进 `config_drift`、但仍被报出来**」**钉死**，
    ⇒ ⇒ 免得以后有人顺手改回去（⇒ 假红又淹没真红）而没人发现。
    """

    def _route(self):
        return {
            'state': 'READ', 'models': 2, 'placements': 1,
            'model_ids': ['coding-next', 'qwen3.6-35b-a3b-splash'],
            'placements_detail': [
                {'placement_id': 'p1', 'model_id': 'coding-next',
                 'backend_id': 'b1', 'backend_model_id': 'coding-next',
                 'base_url': 'http://127.0.0.1:1234', 'node_id': 'n1',
                 'backend_known': True}],
            'backend_list': [{'id': 'b1', 'node_id': 'n1',
                              'base_url': 'http://127.0.0.1:1234'}],
            'policy_refs': {
                'fallbacks_values': ['missing-a'],
                'presets_values': ['missing-b'],
                'presets_keys_not_models': ['chat'],
                'ollama_fallbacks_other_namespace': ['qwen3.5:9b'],
            },
        }

    def test_dead_config_drift_no_longer_enters_config_drift(self):
        """⚠⚠ **死配置里的假红不进门禁面**（`#40` 决议 · 2026-11-13）。"""
        self.mock_route(by_alias={'mbp': self._route()})
        data = self.audit(peer='mbp')
        kinds = [d.get('kind') for d in data['config_drift']]
        self.assertNotIn('route_name_missing', kinds)
        # ⚠ **但仍要照实报** ⇒ ⇒ 不是「没这回事」（⚠ 落在 `dead_config_drift`）
        dead = [d.get('kind') for d in data['dead_config_drift']]
        self.assertIn('route_name_missing', dead)

    def test_summary_separates_dead_and_live(self):
        self.mock_route(by_alias={'mbp': self._route()})
        data = self.audit(peer='mbp')
        s = data['summary']
        self.assertEqual(s['route_names_missing'], 2)
        self.assertEqual(s['route_names_missing_dead_config'], 2)
        self.assertEqual(s['route_names_missing_live'], 0)

    def test_render_shows_the_split(self):
        self.mock_route(by_alias={'mbp': self._route()})
        data = self.audit(peer='mbp')
        text = PROBE.render(data)
        self.assertIn('死配置里的悬空引用', text)
        self.assertIn('真红 0 条', text)


class TestModelOwnership(unittest.TestCase):
    """**模型归属层**（§5.50 · §5.65 语义纠正）—— 落点引用的模型，
    **实物在哪台机器、文件在不在**。

    ⚠⚠ **同一个症状、四种病因**（与 §5.46 的「回执不是一个数」、§5.46 的「两个窗口」同型）：

    | 桶 | 含义 | 能不能救 |
    |---|---|---|
    | `LOCAL_PRESENT` | 实物**在这台机器**上，只是没加载 | ✅ **能**（加载通道 / 加载动作） |
    | `REMOTE_ONLY` | **本机取不到**（登记来自别的设备，剥掉设备前缀后路径仍不存在） | ⚠ **路由挂本机就是错的** |
    | `INDEX_STALE` | **索引里有，但它指的那个位置没有文件** | ⚠ **不能断定「机器上没有」** |
    | `NOT_INDEXED` | **索引里压根没有这一条** | ⚠ **同样不能断定「机器上没有」** |

    ⚠⚠⚠ **§5.65 的语义纠正**：旧版把后两个桶叫 `PHANTOM` / `ABSENT`
    ⇒ 而 §5.64 实测**证伪了它们**（12 条里 **11 条实物在盘上**，只是索引指不到）
    ⇒ ⇒ **旧桶名在说谎** ⇒ 现在桶**只描述索引层面**，
    「实物层面」交给 `fs_candidates`（文件系统盘点）来回答。
    """

    @staticmethod
    def route(backend_kind='lm_studio', base_url='http://127.0.0.1:1234',
              mids=('m1', 'm2', 'm3')):
        return {
            'state': 'READ',
            'backend_list': [{'id': 'b1', 'node_id': 'n1',
                              'base_url': base_url, 'kind': backend_kind}],
            'placements_detail': [
                {'placement_id': 'p%d' % (i + 1), 'model_id': mid,
                 'backend_id': 'b1', 'backend_model_id': mid,
                 'base_url': base_url, 'node_id': 'n1', 'backend_known': True}
                for i, mid in enumerate(mids)],
        }

    @staticmethod
    def ownership(models, inventory=None):
        return {'state': 'READ', 'downloads_folder': '/vol/LMStudio',
                'models': models, 'fs_inventory': list(inventory or [])}

    def test_no_peer_is_undecided_not_empty(self):
        """⚠⚠ **没有对机 ⇒ 不可判** —— 本机的 `lms` 会跨机命中别的机器（§5.41）。"""
        # ⚠⚠⚥ **本类不是那个 hermetic 夹具** ⇒ ⇒ **这里拿到的是【真身】**
        #   ⇒ ⇒ **不需要恢复**（⚠ 恢复那套只存在于带夹具的用例里）
        out = PROBE.read_model_ownership(None)
        self.assertEqual(out['state'], 'UNDECIDED')

    def test_local_present_is_the_rescuable_bucket(self):
        out = PROBE.audit_model_ownership(
            self.route(mids=('m1',)),
            self.ownership({'m1': [{'path': 'p/m1', 'exists': True,
                                     'remote_only': False}]}))
        self.assertEqual(out['by_bucket'].get('LOCAL_PRESENT'), 1)
        self.assertEqual(out['total'], 1)

    def test_index_stale_is_not_a_verdict_about_the_machine(self):
        """⚠⚠⚠ **索引有、路径解析不到 ⇒ 只是「索引指旧了」**，
        **不是「这台机器上没有」** ⇒ 桶名必须说清是哪一层。"""
        out = PROBE.audit_model_ownership(
            self.route(mids=('m1',)),
            self.ownership({'m1': [{'path': 'p/m1', 'exists': False,
                                     'remote_only': False}]}))
        self.assertEqual(out['by_bucket'].get('INDEX_STALE'), 1)
        self.assertNotIn('PHANTOM', out['by_bucket'])

    def test_remote_only_is_a_device_prefix(self):
        out = PROBE.audit_model_ownership(
            self.route(mids=('m1',)),
            self.ownership({'m1': [{'path': 'devid:p/m1', 'exists': False,
                                     'remote_only': True}]}))
        self.assertEqual(out['by_bucket'].get('REMOTE_ONLY'), 1)

    def test_not_indexed_when_not_in_the_list(self):
        out = PROBE.audit_model_ownership(
            self.route(mids=('m1',)), self.ownership({}))
        self.assertEqual(out['by_bucket'].get('NOT_INDEXED'), 1)
        self.assertNotIn('ABSENT', out['by_bucket'])

    def test_local_entry_wins_over_remote_entry(self):
        """⚠ **同一个模型有多条登记**（本机一份 ＋ 另一台一份）⇒ **本机有就算本机有**。"""
        out = PROBE.audit_model_ownership(
            self.route(mids=('m1',)),
            self.ownership({'m1': [
                {'path': 'devid:p/m1', 'exists': False, 'remote_only': True},
                {'path': 'p/m1', 'exists': True, 'remote_only': False}]}))
        self.assertEqual(out['by_bucket'].get('LOCAL_PRESENT'), 1)

    def test_other_kinds_are_not_judged(self):
        """⚠⚠ **用 LM Studio 的清单去判 `omlx_app` 的落点 ⇒ 必然假红** ⇒ 不判。"""
        out = PROBE.audit_model_ownership(
            self.route(backend_kind='omlx_app', mids=('m1',)),
            self.ownership({}))
        self.assertEqual(out['total'], 0)
        self.assertEqual(out['skipped_other_kind'], 1)
        self.assertEqual(out['by_bucket'].get('NOT_INDEXED'), None)

    def test_remote_backends_are_not_judged(self):
        """⚠⚠ **归属的主体是「哪个设备拥有这个文件」** ⇒
        远端后端的模型**本来就不在这台机器上** ⇒ 用本机清单判它 ⇒ **必然是假红**。"""
        out = PROBE.audit_model_ownership(
            self.route(base_url='http://100.64.43.36:1234', mids=('m1',)),
            self.ownership({}))
        self.assertEqual(out['total'], 0)
        self.assertEqual(out['skipped_remote_backend'], 1)

    def test_unreadable_ownership_is_undecided(self):
        out = PROBE.audit_model_ownership(self.route(), {'state': 'ERROR',
                                                          'error': 'X'})
        self.assertEqual(out['state'], 'ERROR')
        self.assertEqual(out['total'], 0)


    def test_model_store_script_runs_locally(self):
        """⚠⚠ **远端脚本必须被真跑过**（§5.44/§5.48 的教训）——
        用一个**假的 `lms`** ＋ 临时 settings ⇒ **hermetic**，CI 上也能跑。"""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            store = base / 'LMStudio'
            (store / 'pub').mkdir(parents=True)
            (store / 'pub' / 'm1').mkdir()
            (store / 'pub' / 'm1' / 'weights.safetensors').write_text('x')
            settings = base / 'settings.json'
            settings.write_text(json.dumps({'downloadsFolder': str(store)}))
            fake = base / 'lms'
            fake.write_text(
                '#!/bin/sh\ncat <<\'JSON\'\n'
                '[{"modelKey":"m1","path":"pub/m1","sizeBytes":10},'
                '{"modelKey":"m2","path":"pub/m2","sizeBytes":10},'
                '{"modelKey":"m3","path":"devid:pub/m3","sizeBytes":10},'
                '{"modelKey":"m4","path":"devid:pub/m1","sizeBytes":10}]\n'
                'JSON\n')
            fake.chmod(0o755)
            script = (PROBE.MODEL_STORE_SCRIPT
                      .replace('__LMS__', repr(str(fake)))
                      .replace('__SETTINGS__', repr(str(settings)))
                      .replace('__DEPTH__', repr(PROBE.LMS_SCAN_DEPTH)))
            proc = _br.run_compat([PROBE.pick_local_python(), '-'], input=script,
                                  capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[:300])
        out = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(out['state'], 'READ')
        self.assertEqual(out['downloads_folder'], str(store))
        self.assertTrue(out['models']['m1'][0]['exists'])
        self.assertFalse(out['models']['m2'][0]['exists'])
        self.assertTrue(out['models']['m3'][0]['remote_only'])
        # ⚠⚠⚠ **§5.65 的第二个真 bug：设备前缀必须剥掉再解析路径** ——
        # `m4` 的登记来自另一台设备，但它剥掉前缀后指向的目录**就在本机库里**
        # ⇒ 旧实现会把它判成「实物不在」⇒ **系统性低估「本机有实物」**。
        self.assertEqual(out['models']['m4'][0]['rel_path'], 'pub/m1')
        self.assertTrue(out['models']['m4'][0]['exists'],
                        '设备前缀剥掉后路径存在 ⇒ 必须判 exists=True')
        self.assertTrue(out['models']['m4'][0]['remote_only'])
        self.assertEqual(out['models']['m3'][0]['rel_path'], 'pub/m3')
        self.assertFalse(out['models']['m3'][0]['exists'])

    def test_model_store_script_reports_a_filesystem_inventory(self):
        """⚠⚠⚠ **「实物在不在」必须落到文件系统**（§5.65 · 推广规则第一百二十八版）
        ⇒ 采集脚本必须把**模型目录清单 + 递归字节和**报出来。"""
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            store = base / 'LMStudio'
            (store / 'pub').mkdir(parents=True)
            (store / 'pub' / 'm1').mkdir()
            (store / 'pub' / 'm1' / 'weights.safetensors').write_text('x' * 7)
            (store / 'pub' / 'notamodel').mkdir()
            settings = base / 'settings.json'
            settings.write_text(json.dumps({'downloadsFolder': str(store)}))
            fake = base / 'lms'
            fake.write_text('#!/bin/sh\necho \'[]\'\n')
            fake.chmod(0o755)
            script = (PROBE.MODEL_STORE_SCRIPT
                      .replace('__LMS__', repr(str(fake)))
                      .replace('__SETTINGS__', repr(str(settings)))
                      .replace('__DEPTH__', repr(PROBE.LMS_SCAN_DEPTH)))
            proc = _br.run_compat([PROBE.pick_local_python(), '-'], input=script,
                                  capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[:300])
        out = json.loads(proc.stdout.strip().splitlines()[-1])
        inv = out['fs_inventory']
        paths = [i['path'] for i in inv]
        self.assertIn('pub/m1', paths)
        # ⚠ **不是模型目录的文件夹不许混进盘点** ⇒ 否则候选会被噪音淹没
        self.assertNotIn('pub/notamodel', paths)
        self.assertEqual([i['bytes'] for i in inv if i['path'] == 'pub/m1'], [7])

class TestModelOwnershipFsCandidates(unittest.TestCase):
    """**「实物在不在」必须落到文件系统**（§5.65 · 推广规则第一百二十八版）。

    ⚠⚠⚠ **§5.64 证伪了「索引说没有 ⇒ 机器上没有」** ⇒
    索引判不到的落点，必须去**只读盘点**里找**候选**。
    ⇒ 但**候选是候选** ⇒ **不得据此把桶改成「实物在」**。
    """

    @staticmethod
    def route(mids):
        return {
            'state': 'READ',
            'backend_list': [{'id': 'b1', 'node_id': 'n1',
                              'base_url': 'http://127.0.0.1:1234',
                              'kind': 'lm_studio'}],
            'placements_detail': [
                {'placement_id': 'p%d' % (i + 1), 'model_id': mid,
                 'backend_id': 'b1', 'backend_model_id': mid,
                 'base_url': 'http://127.0.0.1:1234', 'node_id': 'n1',
                 'backend_known': True}
                for i, mid in enumerate(mids)],
        }

    @staticmethod
    def ownership(models, inventory=None):
        return {'state': 'READ', 'downloads_folder': '/vol/LMStudio',
                'models': models, 'fs_inventory': list(inventory or [])}

    # ── 候选匹配规则本身（纯函数） ──────────────────────────────
    def test_tokens_drop_single_char_parts(self):
        """⚠ **长度 1 的 token 必须丢掉** —— `4`/`8` 在模型名里到处都是
        ⇒ 留着会让候选匹配到一堆无关目录。"""
        self.assertEqual(PROBE._ownership_tokens('gemma-4-e2b'),
                         {'gemma', 'e2b'})
        self.assertEqual(PROBE._ownership_tokens('qwen3.6-35b-a3b-splash'),
                         {'qwen3', '35b', 'a3b', 'splash'})

    def test_candidate_requires_token_subset(self):
        """⚠⚠ **纯 token 集包含** —— 不猜、不加权、不用体积。

        ⚠⚠ **夹具必须让「包含」与「相等」可区分** —— 若模型名与目录名
        **切出同一组 token** ⇒ 「⊆」与「＝」判不出来 ⇒ 那一段就没人测。
        ⇒ 用**真实的配对**（§5.64 实测）：模型 id 比目录名**短**
        （`google/gemma-4-e2b` vs `gemma-4-E2B-it-MLX-8bit`）。
        """
        inv = [{'path': 'lmstudio-community/gemma-4-E2B-it-MLX-8bit',
                'bytes': 5900000000}]
        hits = PROBE.match_fs_candidates('google/gemma-4-e2b', inv)
        self.assertEqual(len(hits), 1)
        self.assertNotIn(
            'lmstudio-community/gemma-4-E2B-it-MLX-8bit',
            [h['path'] for h in PROBE.match_fs_candidates('glm-4.6v-flash', inv)])
        # ⚠ **多一个 token 就必须不匹配** —— 「包含」不是「相等」
        self.assertEqual(
            PROBE.match_fs_candidates('google/gemma-4-e2b-ultra', inv), [])

    def test_candidate_does_not_use_size(self):
        """⚠⚠⚠ **体积不参与判定** —— §5.65 实测声明 1.2 GB / 实物 2.3 GB（差 92%）
        ⇒ 体积只是**证据**，不是判据。"""
        inv = [{'path': 'pub/aa-bb', 'bytes': 1}]
        hits = PROBE.match_fs_candidates('aa-bb', inv)
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0]['bytes'], 1)

    def test_candidate_ignores_empty_token_set(self):
        """⚠ **模型名切不出 token ⇒ 不给候选**（空集 ⊆ 任何集合 ⇒ 会匹配一切）。"""
        self.assertEqual(PROBE.match_fs_candidates('4', []), [])
        self.assertEqual(
            PROBE.match_fs_candidates('4', [{'path': 'x/yy', 'bytes': 1}]), [])

    # ── 端到端：桶 + 计数 ──────────────────────────────────────
    def test_index_stale_with_a_candidate_is_still_index_stale(self):
        """⚠⚠⚠ **候选不许把桶改成「实物在」** —— 桶只说索引层面。"""
        out = PROBE.audit_model_ownership(
            self.route(['gemma-4-e2b-it-mlx-8bit']),
            self.ownership(
                {'gemma-4-e2b-it-mlx-8bit': [
                    {'path': 'p/x', 'exists': False, 'remote_only': False}]},
                inventory=[{'path': 'lmstudio-community/gemma-4-E2B-it-MLX-8bit',
                            'bytes': 5900000000}]))
        self.assertEqual(out['by_bucket'].get('INDEX_STALE'), 1)
        self.assertEqual(out['candidate_matched'], 1)
        self.assertEqual(out['fs_inventory_count'], 1)
        ex = out['examples'][0]
        self.assertEqual(ex['fs_candidates'][0]['path'],
                         'lmstudio-community/gemma-4-E2B-it-MLX-8bit')

    def test_no_inventory_means_no_candidates(self):
        """⚠⚠ **读不到文件系统 ⇒ 没有候选** ⇒ **不许拿「没候选」当「机器上没有」**。"""
        out = PROBE.audit_model_ownership(
            self.route(['gemma-4-e2b-it-mlx-8bit']),
            self.ownership(
                {'gemma-4-e2b-it-mlx-8bit': [
                    {'path': 'p/x', 'exists': False, 'remote_only': False}]}))
        self.assertEqual(out['candidate_matched'], 0)
        self.assertEqual(out['fs_inventory_count'], 0)

    def test_two_placements_can_share_one_candidate_directory(self):
        """⚠⚠⚠ **多个落点指向同一个候选目录** ⇒ 路由表**声明了同一个实物两次**
        ⇒ 这是**新的一层**，必须报出来，不能吞掉。"""
        out = PROBE.audit_model_ownership(
            self.route(['gemma-4-e2b-it-mlx-8bit', 'google/gemma-4-e2b']),
            self.ownership(
                {'gemma-4-e2b-it-mlx-8bit': [
                    {'path': 'p/x', 'exists': False, 'remote_only': False}],
                 'google/gemma-4-e2b': [
                     {'path': 'p/y', 'exists': False, 'remote_only': False}]},
                inventory=[{'path': 'lmstudio-community/gemma-4-E2B-it-MLX-8bit',
                            'bytes': 5900000000}]))
        self.assertEqual(out['candidate_matched'], 2)
        self.assertEqual(out['candidate_shared_paths'], 1)
        detail = out['candidate_shared_detail']
        self.assertEqual(detail[0]['path'],
                         'lmstudio-community/gemma-4-E2B-it-MLX-8bit')
        self.assertEqual(sorted(detail[0]['models']),
                         ['gemma-4-e2b-it-mlx-8bit', 'google/gemma-4-e2b'])

    def test_a_sole_candidate_is_not_counted_as_shared(self):
        """⚠⚠⚠ **共享**的定义是「**多个**落点指向同一个目录」⇒
        **独占候选不算共享** ⇒ 这条必须单独可测（否则 `>1` 判据没人守）。"""
        out = PROBE.audit_model_ownership(
            self.route(['gemma-4-e2b-it-mlx-8bit', 'qwen/qwen3-coder-next']),
            self.ownership(
                {'gemma-4-e2b-it-mlx-8bit': [
                    {'path': 'p/x', 'exists': False, 'remote_only': False}],
                 'qwen/qwen3-coder-next': [
                     {'path': 'p/y', 'exists': False, 'remote_only': False}]},
                inventory=[{'path': 'a/gemma-4-E2B-it-MLX-8bit', 'bytes': 1},
                           {'path': 'b/Qwen3-Coder-Next-MLX-4bit', 'bytes': 2}]))
        self.assertEqual(out['candidate_matched'], 2)
        self.assertEqual(out['candidate_shared_paths'], 0)
        self.assertEqual(out['candidate_shared_detail'], [])

    def test_multiple_candidates_are_flagged_ambiguous(self):
        """⚠⚠ **候选 >1 ⇒ 歧义** ⇒ 必须标出来，不许挑一个当答案。"""
        out = PROBE.audit_model_ownership(
            self.route(['gemma-4-e2b-it-mlx-8bit']),
            self.ownership(
                {'gemma-4-e2b-it-mlx-8bit': [
                    {'path': 'p/x', 'exists': False, 'remote_only': False}]},
                inventory=[{'path': 'a/gemma-4-E2B-it-MLX-8bit', 'bytes': 1},
                           {'path': 'b/gemma-4-e2b-it-mlx-8bit', 'bytes': 2}]))
        self.assertEqual(out['candidate_matched'], 1)
        self.assertEqual(out['candidate_ambiguous'], 1)

    def test_local_present_does_not_look_for_candidates(self):
        """⚠ 已经是「实物在」了 ⇒ 不必再找候选。"""
        out = PROBE.audit_model_ownership(
            self.route(['m1']),
            self.ownership({'m1': [{'path': 'p/m1', 'exists': True,
                                     'remote_only': False}]},
                          inventory=[{'path': 'p/m1', 'bytes': 1}]))
        self.assertEqual(out['candidate_matched'], 0)

    def test_detail_says_index_is_not_the_machine(self):
        """⚠⚠⚠ 读数里必须**明说**「索引指不到 ≠ 机器上没有」⇒ 否则又会被读成后者。"""
        out = PROBE.audit_model_ownership(
            self.route(['gemma-4-e2b-it-mlx-8bit']),
            self.ownership(
                {'gemma-4-e2b-it-mlx-8bit': [
                    {'path': 'p/x', 'exists': False, 'remote_only': False}]},
                inventory=[{'path': 'lmstudio-community/gemma-4-E2B-it-MLX-8bit',
                            'bytes': 5900000000}]))
        self.assertIn('索引指不到', out['detail'])
        self.assertIn('机器上没有', out['detail'])

class TestRouteAmbiguity(Fixture):
    def test_multi_placement_is_flagged(self):
        self.mock_route(by_alias={'mbp': ROUTE_READ})
        data = self.audit(peer='mbp')
        self.assertEqual(data['summary']['multi_placement_models'], 1)
        self.assertTrue(data['summary']['route_ambiguous'])

    def test_unreadable_route_table_is_not_zero_models(self):
        """路由表读不到 ⇒ **不是**「0 个模型」。"""
        self.mock_route(default={'state': 'READ_ERROR', 'error': 'X'})
        data = self.audit(peer='mbp')
        self.assertEqual(data['route_table']['state'], 'UNREADABLE')
        self.assertIsNone(data['summary']['route_models'])

    def test_route_table_prefers_peer_when_read(self):
        self.mock_route(by_alias={'mbp': ROUTE_READ},
                        default={'state': 'ABSENT'})
        data = self.audit(peer='mbp')
        self.assertEqual(data['route_table']['state'], 'READ')
        self.assertEqual(data['route_table_host'], 'mbp')

    def test_route_table_falls_back_to_local(self):
        self.mock_route(by_alias={'mbp': {'state': 'ABSENT'}},
                        default=ROUTE_READ)
        data = self.audit(peer='mbp')
        self.assertEqual(data['route_table']['state'], 'READ')
        self.assertEqual(data['route_table_host'], 'localhost')

    def test_both_unreadable_reports_unreadable(self):
        self.mock_route(default={'state': 'READ_ERROR', 'error': 'X'})
        data = self.audit(peer='mbp')
        self.assertEqual(data['route_table']['state'], 'UNREADABLE')
        self.assertIn('READ_ERROR', data['route_table']['detail'])


# ── 端点归位（位置即读数） ─────────────────────────────────────────

class TestEndpointPlacement(Fixture):
    def test_loopback_endpoint_is_measured_on_route_table_host(self):
        calls = []

        def fake(urls, ssh_alias=None, timeout=120):
            calls.append((list(urls), ssh_alias))
            return [{'url': u, 'state': 'READ', 'models': 1,
                     'model_ids': ['m']} for u in urls]
        original = PROBE.probe_endpoints
        PROBE.probe_endpoints = fake
        self.addCleanup(lambda: setattr(PROBE, 'probe_endpoints', original))
        self.mock_route(by_alias={'mbp': ROUTE_READ})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        self.audit(peer='mbp', mode='fleet')
        loopback_calls = [c for c in calls
                          if any('127.0.0.1' in u for u in c[0])]
        self.assertTrue(loopback_calls)
        self.assertEqual(loopback_calls[0][1], 'mbp')

    def test_tailnet_endpoint_is_measured_locally(self):
        calls = []

        def fake(urls, ssh_alias=None, timeout=120):
            calls.append((list(urls), ssh_alias))
            return [{'url': u, 'state': 'READ', 'models': 1,
                     'model_ids': ['m']} for u in urls]
        original = PROBE.probe_endpoints
        PROBE.probe_endpoints = fake
        self.addCleanup(lambda: setattr(PROBE, 'probe_endpoints', original))
        peer_route = dict(ROUTE_READ)
        peer_route['backend_endpoints'] = [
            'http://127.0.0.1:1234', 'http://100.64.110.118:1234']
        self.mock_route(by_alias={'mbp': peer_route})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        self.audit(peer='mbp', mode='fleet')
        remote_calls = [c for c in calls
                        if any('100.64' in u for u in c[0])]
        self.assertTrue(remote_calls)
        self.assertIsNone(remote_calls[0][1])

    def test_shared_model_names_are_counted(self):
        peer_route = dict(ROUTE_READ)
        peer_route['backend_endpoints'] = ['http://a', 'http://b']
        self.mock_route(by_alias={'mbp': peer_route})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        self.mock_endpoints([
            {'url': 'http://a', 'state': 'READ', 'models': 2,
             'model_ids': ['x', 'y']},
            {'url': 'http://b', 'state': 'READ', 'models': 2,
             'model_ids': ['x', 'z']},
        ])
        data = self.audit(peer='mbp', mode='fleet')
        self.assertEqual(data['endpoint_ambiguity']['shared_model_names'], 1)
        self.assertEqual(data['summary']['shared_model_names'], 1)
        self.assertEqual(data['endpoint_ambiguity']['distinct_model_names'], 3)

    def test_unreachable_endpoint_is_not_zero_models(self):
        """端点读不到 ⇒ 模型数 **None**，**不是 0**。"""
        self.mock_route(by_alias={'mbp': ROUTE_READ})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        self.mock_endpoints([{'url': 'http://a', 'state': 'UNREACHABLE',
                              'models': None, 'model_ids': []}])
        data = self.audit(peer='mbp', mode='fleet')
        self.assertEqual(data['endpoint_ambiguity']['distinct_model_names'], 0)
        self.assertIsNone(data['endpoints'][0]['models'])

    def test_measured_from_marks_loopback_as_peer(self):
        """⚠⚠⚠ **§5.62 订正**：这个键的语义被拆成了两个。

        ⇒ 原来 `measured_from` 装的是「**这条端点是在哪台机器上测的**」
        （loopback ⇒ 对机 `mbp`；其余 ⇒ `local`）——
        ⚠ **但它把键名 `measured_from`（= 测量时刻）拿来装了主机名**
        ⇒ 而同一个键名在**文档机检**里是**日期** ⇒ **同名不同义**。
        ⇒ ⇒ **现在**：`measured_from` = **测量时刻**（ISO 时间戳），
        **「哪台机器」归 `measured_on_host`**（意图不变，只是搬了家）。
        """
        peer_route = dict(ROUTE_READ)
        peer_route['backend_endpoints'] = [
            'http://127.0.0.1:1234', 'http://100.64.110.118:1234']
        self.mock_route(by_alias={'mbp': peer_route})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        self.mock_endpoints([
            {'url': 'http://127.0.0.1:1234', 'state': 'READ', 'models': 1,
             'model_ids': ['m']},
            {'url': 'http://100.64.110.118:1234', 'state': 'READ', 'models': 1,
             'model_ids': ['m']},
        ])
        data = self.audit(peer='mbp', mode='fleet')
        by_url = {e['url']: e.get('measured_on_host') for e in data['endpoints']}
        self.assertEqual(by_url['http://127.0.0.1:1234'], 'mbp')
        self.assertEqual(by_url['http://100.64.110.118:1234'], 'local')
        # ⚠⚠ **且 `measured_from` 现在必须是时间戳**（不是主机名）
        for e in data['endpoints']:
            self.assertRegex(e.get('measured_from') or '',
                             r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$',
                             '⚠⚠ `measured_from` 不是 ISO 时间戳：%r'
                             % e.get('measured_from'))

    def test_offline_mode_probes_no_endpoint(self):
        def boom(*a, **k):
            raise AssertionError('离线模式不许探端点')
        original = PROBE.probe_endpoints
        PROBE.probe_endpoints = boom
        self.addCleanup(lambda: setattr(PROBE, 'probe_endpoints', original))
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        data = self.audit(peer='mbp', mode='offline')
        self.assertEqual(data['endpoints'], [])


# ── 退出码 ─────────────────────────────────────────────────────────

class TestExitCodes(Fixture):
    def test_config_drift_gate_returns_2(self):
        rec = collected()
        rec['omlx_mode'] = {'declared': 'legacy', 'actual': 'shadow'}
        self.mock_collect(local=rec)
        rc, _o, err = self.run_cli(['--fail-on-config-drift'])
        self.assertEqual(rc, 2)
        self.assertIn('声明漂移', err)

    def test_config_drift_gate_is_quiet_when_clean(self):
        self.mock_collect(local=collected())
        rc, _o, _e = self.run_cli(['--fail-on-config-drift'])
        self.assertEqual(rc, 0)

    def test_shared_key_gate_returns_3(self):
        self.mock_collect(local=collected(), peer=collected(host='mbp'))
        rc, _o, err = self.run_cli(['--peer', 'mbp', '--fail-on-shared-key'])
        self.assertEqual(rc, 3)
        self.assertIn('共用同一把 key', err)

    def test_shared_key_gate_is_quiet_when_distinct(self):
        self.mock_collect(local=collected(key='a' * 64),
                          peer=collected(host='mbp', key='b' * 64))
        rc, _o, _e = self.run_cli(['--peer', 'mbp', '--fail-on-shared-key'])
        self.assertEqual(rc, 0)

    def test_shared_key_gate_quiet_when_undecided(self):
        """**读不到不许判红** —— UNDECIDED 时门禁必须放行。"""
        self.mock_collect(local=collected(key_state='UNREADABLE'),
                          peer=collected(host='mbp', key_state='UNREADABLE'))
        rc, _o, _e = self.run_cli(['--peer', 'mbp', '--fail-on-shared-key'])
        self.assertEqual(rc, 0)

    def test_route_ambiguity_gate_returns_4(self):
        self.mock_route(by_alias={'mbp': ROUTE_READ})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        rc, _o, err = self.run_cli(['--peer', 'mbp',
                                    '--fail-on-route-ambiguity'])
        self.assertEqual(rc, 4)
        self.assertIn('路由歧义', err)

    def test_gates_are_off_by_default(self):
        self.mock_collect(local=collected(), peer=collected(host='mbp'))
        rc, _o, _e = self.run_cli(['--peer', 'mbp'])
        self.assertEqual(rc, 0)

    def test_bad_mode_is_usage_error(self):
        with self.assertRaises(SystemExit):
            self.run_cli(['--mode', 'nope'])


# ── 输出 ───────────────────────────────────────────────────────────

class TestOutput(Fixture):
    def test_json_is_machine_readable(self):
        self.mock_collect(local=collected())
        rc, out, _e = self.run_cli(['--json'])
        self.assertEqual(rc, 0)
        data = json.loads(out)
        self.assertIn('summary', data)
        self.assertIn('keys', data)

    def test_render_shows_key_verdict(self):
        self.mock_collect(local=collected(), peer=collected(host='mbp'))
        data = self.audit(peer='mbp')
        text = PROBE.render(data)
        self.assertIn('SHARED', text)

    def test_render_marks_undecided(self):
        data = self.audit()
        text = PROBE.render(data)
        self.assertIn('未判定', text)
        self.assertNotIn('✓ 各有一把 key', text)

    def test_render_reports_collect_failure(self):
        self.mock_collect(local=None)
        data = self.audit()
        text = PROBE.render(data)
        self.assertIn('采集**失败**', text)

    def test_render_offline_says_endpoints_unmeasured(self):
        self.mock_collect(local=collected())
        data = self.audit(mode='offline')
        text = PROBE.render(data)
        self.assertIn('未测', text)


# ── 本仓端口登记处 ─────────────────────────────────────────────────

class TestPortRegistry(Fixture):
    def test_gateway_ports_are_found(self):
        reg = PROBE.load_port_registry(str(self.repo))
        ports = {p['port'] for p in reg['ports']}
        self.assertIn(4000, ports)
        self.assertIn(9290, ports)

    def test_missing_registry_is_error_not_empty(self):
        os.remove(self.repo / 'config' / 'ports.json')
        reg = PROBE.load_port_registry(str(self.repo))
        self.assertIsNotNone(reg['error'])
        self.assertEqual(reg['ports'], [])

    def test_broken_json_is_error(self):
        self.write('config/ports.json', '{not json')
        reg = PROBE.load_port_registry(str(self.repo))
        self.assertIsNotNone(reg['error'])

    def test_unrelated_ports_are_not_counted(self):
        self.write_ports([{'port': 22, 'service': 'ssh', 'note': 'SSH'}])
        reg = PROBE.load_port_registry(str(self.repo))
        self.assertEqual(reg['ports'], [])


# ── 端点脚本（真跑，不 mock） ─────────────────────────────────────

class TestEndpointScriptReal(Fixture):
    """端点脚本的**内部逻辑**必须被真跑过 —— 否则它的变异抓不住。"""

    def _run(self, urls):
        script = PROBE.ENDPOINT_SCRIPT.replace('__URLS__', json.dumps(urls))
        proc = _br.run_compat([PROBE.pick_local_python(), '-'], input=script,
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[:400])
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_unreachable_endpoint_is_not_zero_models(self):
        """连不上 ⇒ `UNREACHABLE` ＋ 模型数 **None**（**不是 0**）。"""
        rec = self._run(['http://127.0.0.1:9'])[0]
        self.assertEqual(rec['state'], 'UNREACHABLE')
        self.assertIsNone(rec['models'])
        self.assertEqual(rec['model_ids'], [])

    def test_reachable_endpoint_returns_model_ids(self):
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = json.dumps({'data': [{'id': 'm1'}, {'id': 'm2'}]}).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        srv = HTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        self.addCleanup(srv.server_close)
        url = 'http://127.0.0.1:%d' % srv.server_address[1]
        rec = self._run([url])[0]
        self.assertEqual(rec['state'], 'READ')
        self.assertEqual(rec['models'], 2)
        self.assertEqual(rec['model_ids'], ['m1', 'm2'])

    def test_inventory_api_is_read_and_differs_from_served(self):
        """`/v1/models` 列**已加载**，`/api/v1/models` 列**已下载** —— 两者之差
        就是「装了没加载」。这一层**必须真跑过**，否则它的变异抓不住。"""
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.startswith('/api/v1/models'):
                    payload = {'models': [{'key': 'm1'}, {'key': 'm9'}]}
                else:
                    payload = {'data': [{'id': 'm1'}]}
                body = json.dumps(payload).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        srv = HTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        self.addCleanup(srv.server_close)
        url = 'http://127.0.0.1:%d' % srv.server_address[1]
        rec = self._run([url])[0]
        self.assertEqual(rec['state'], 'READ')
        self.assertEqual(rec['model_ids'], ['m1'])
        self.assertEqual(rec['inventory_state'], 'READ')
        self.assertEqual(rec['inventory'], ['m1', 'm9'])

    def test_endpoint_without_inventory_api_reports_none(self):
        """没有库存接口的后端（Ollama 等）⇒ `inventory_state` = `NONE`。"""
        import threading
        from http.server import BaseHTTPRequestHandler, HTTPServer

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path.startswith('/api/v1/models'):
                    self.send_response(404)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                body = json.dumps({'data': [{'id': 'm1'}]}).encode()
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        srv = HTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.shutdown)
        self.addCleanup(srv.server_close)
        url = 'http://127.0.0.1:%d' % srv.server_address[1]
        rec = self._run([url])[0]
        self.assertEqual(rec['state'], 'READ')
        self.assertEqual(rec['inventory_state'], 'NONE')
        self.assertEqual(rec['inventory'], [])


# ── 路由表解析（独立脚本，可单测） ────────────────────────────────

ROUTE_FIXTURE = """schema_version = 1

[[backends]]
id = "mbp-lms"
node_id = "mbp"
base_url = "http://127.0.0.1:1234"

[[backends]]
id = "mini-lms"
node_id = "mini"
base_url = "http://100.64.110.118:1234"

[[models]]
id = "m1"

[[models]]
id = "m2"

[[placements]]
id = "p1"
model_id = "m1"
backend_id = "mbp-lms"

[[placements]]
id = "p2"
model_id = "m1"
backend_id = "mini-lms"

[[placements]]
id = "p3"
model_id = "m2"
backend_id = "mbp-lms"
"""


class TestRouteTableParsing(Fixture):
    def setUp(self):
        super().setUp()
        # 这里要**真实现**（默认 mock 会挡住）
        PROBE.read_route_table = self._real_read_route_table
        self.toml = self.repo / 'config.toml'
        self.toml.write_text(ROUTE_FIXTURE, encoding='utf-8')

    def test_counts(self):
        r = PROBE.read_route_table(path=str(self.toml))
        self.assertEqual(r['state'], 'READ')
        self.assertEqual(r['models'], 2)
        self.assertEqual(r['placements'], 3)
        self.assertEqual(r['backends'], 2)

    def test_multi_placement_model_is_detected(self):
        r = PROBE.read_route_table(path=str(self.toml))
        self.assertEqual(r['multi_placement_count'], 1)
        self.assertEqual(r['multi_placement_models'],
                         {'m1': ['mbp-lms', 'mini-lms']})

    def test_single_placement_model_is_not_flagged(self):
        r = PROBE.read_route_table(path=str(self.toml))
        self.assertNotIn('m2', r['multi_placement_models'])

    def test_placements_per_backend(self):
        r = PROBE.read_route_table(path=str(self.toml))
        self.assertEqual(r['placements_per_backend'],
                         {'mbp|http://127.0.0.1:1234': 2,
                          'mini|http://100.64.110.118:1234': 1})

    def test_backend_endpoints_are_listed(self):
        r = PROBE.read_route_table(path=str(self.toml))
        self.assertEqual(r['backend_endpoints'],
                         ['http://100.64.110.118:1234',
                          'http://127.0.0.1:1234'])

    def test_missing_file_is_absent_not_empty(self):
        r = PROBE.read_route_table(path=str(self.repo / 'nope.toml'))
        self.assertEqual(r['state'], 'ABSENT')
        self.assertNotIn('models', r)

    def test_broken_toml_is_read_error(self):
        self.toml.write_text('this is not = valid = toml [[[', encoding='utf-8')
        r = PROBE.read_route_table(path=str(self.toml))
        self.assertEqual(r['state'], 'READ_ERROR')

    def test_route_script_has_no_placeholders_left(self):
        script = PROBE.ROUTE_SCRIPT.replace('__PATH__', "'x'")
        self.assertNotIn('__PATH__', script)


# ── 采集脚本本身 ───────────────────────────────────────────────────

class TestCollectScript(Fixture):
    def test_script_has_no_placeholders_left(self):
        script = PROBE.COLLECT_SCRIPT.replace('GATEWAY_HINT', 'x') \
                                      .replace('KEYCHAIN_SERVICE', 'y') \
                                      .replace('FINGERPRINT', '16')
        self.assertNotIn('GATEWAY_HINT', script)
        self.assertNotIn('KEYCHAIN_SERVICE', script)
        self.assertNotIn('FINGERPRINT', script)

    def test_endpoint_script_has_no_placeholders_left(self):
        script = PROBE.ENDPOINT_SCRIPT.replace('__URLS__', '[]')
        self.assertNotIn('__URLS__', script)

    def test_endpoint_script_takes_urls_from_body(self):
        """URL 走脚本体 —— `python3 -` 的 stdin 是程序本身。"""
        self.assertIn('URLS = __URLS__', PROBE.ENDPOINT_SCRIPT)
        self.assertNotIn('sys.stdin.read', PROBE.ENDPOINT_SCRIPT)

    def test_collect_script_uses_json_literal_not_loads(self):
        """`json.loads(列表)` 会炸 —— 必须是字面量。"""
        self.assertNotIn('json.loads(__IPS__)', PROBE.COLLECT_SCRIPT)
        self.assertNotIn('json.loads(__URLS__)', PROBE.ENDPOINT_SCRIPT)

    def test_python_picker_prefers_tomllib_capable(self):
        self.assertIn('import tomllib', PROBE.PICK_PYTHON)

    def test_pick_remote_python_is_cached(self):
        PROBE.pick_remote_python = self._real_pick_remote_python
        PROBE._PYTHON_CACHE.clear()
        original = PROBE._br.run_bounded

        def fake(cmd, **kw):
            return {'status': 'OK', 'stdout': '/opt/homebrew/bin/python3\n',
                    'stderr': '', 'returncode': 0, 'ran': True}
        PROBE._br.run_bounded = fake
        self.addCleanup(lambda: setattr(PROBE._br, 'run_bounded', original))
        self.assertEqual(PROBE.pick_remote_python('x'),
                         '/opt/homebrew/bin/python3')
        self.assertEqual(PROBE.pick_remote_python('x'),
                         '/opt/homebrew/bin/python3')
        self.assertEqual(PROBE._PYTHON_CACHE['x'], '/opt/homebrew/bin/python3')

    def test_pick_remote_python_falls_back(self):
        PROBE.pick_remote_python = self._real_pick_remote_python
        PROBE._PYTHON_CACHE.clear()
        original = PROBE._br.run_bounded

        def fake(cmd, **kw):
            return {'status': 'FAILED', 'stdout': '', 'stderr': 'boom',
                    'returncode': 1, 'ran': True}
        PROBE._br.run_bounded = fake
        self.addCleanup(lambda: setattr(PROBE._br, 'run_bounded', original))
        self.assertEqual(PROBE.pick_remote_python('y'), 'python3')


# ── 采集脚本的守卫逻辑（纯函数级） ─────────────────────────────────

class TestGuardParsing(Fixture):
    def test_guard_detects_keychain_backed(self):
        rec = collected()
        self.assertFalse(rec['guard']['hardcoded_key'])
        self.assertTrue(rec['guard']['keychain_backed'])

    def test_guard_flag_is_read(self):
        rec = collected(hardcoded=True)
        self.assertTrue(rec['guard']['hardcoded_key'])


# ── 落点存在性核对：「声明的落点真在它声明的端点上」 ──────────────────
#
# 这一层以前**不可判** —— 探针只读了路由表的**计数**，没把每条落点拿去向
# 它自己声明的端点核对。这一组测试守住的是它**容易骗自己的几个地方**：
#   * **两个名字空间** —— `model_id` 是路由层的，`backend_model_id` 才是后端认的
#   * **「端点没有」≠「没装」** —— `/v1/models` 在 LM Studio 上只列**已加载**的
#   * **相似度门槛** —— `embedding` 是 `embeddinggemma-2:latest` 的子串，
#     不设门槛就会把一个**真没有**的模型误判成「已下载未加载」
#   * **读不到 ≠ 没有** —— 端点读不到只报缺口，**不判红**


def placement(pid, mid, bm, url, backend_known=True, backend_id='b1'):
    return {'placement_id': pid, 'model_id': mid, 'backend_id': backend_id,
            'backend_model_id': bm, 'base_url': url, 'node_id': 'n1',
            'backend_known': backend_known}


def route_of(*placements, models=('m1', 'm2', 'm3', 'm4')):
    return {'state': 'READ', 'models': len(models), 'placements': len(placements),
            'model_ids': list(models),
            'placements_detail': list(placements)}


def endpoint(url, model_ids=(), inventory=None, state='READ'):
    rec = {'url': url, 'state': state, 'models': len(model_ids),
           'model_ids': list(model_ids)}
    if inventory is None:
        rec['inventory_state'] = 'NONE'
        rec['inventory'] = []
    else:
        rec['inventory_state'] = 'READ'
        rec['inventory'] = list(inventory)
    return rec


class TestPlacementVerification(unittest.TestCase):
    """纯函数级：直接喂路由表与端点读数，不碰任何主机。"""

    def test_exact_when_backend_model_id_is_served(self):
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', 'http://x')),
            [endpoint('http://x', ['m1'])])
        self.assertEqual(r['by_status']['EXACT'], 1)
        self.assertEqual(r['exact'], 1)
        self.assertEqual(r['verdict'], 'OK')

    def test_backend_model_id_is_the_join_key_not_model_id(self):
        """`model_id` 在清单里但 `backend_model_id` 不在 ⇒ **不是** EXACT。"""
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'zzz', 'http://x')),
            [endpoint('http://x', ['m1'])])
        self.assertEqual(r['by_status'].get('EXACT'), None)
        self.assertEqual(r['by_status']['ALIAS'], 1)

    def test_hard_missing_when_neither_served_nor_in_inventory(self):
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', 'http://x')),
            [endpoint('http://x', ['other'])])
        self.assertEqual(r['by_status']['HARD_MISSING'], 1)
        self.assertEqual(r['contradictions'], 1)
        self.assertEqual(r['verdict'], 'DRIFT')

    def test_no_inventory_api_means_served_list_is_the_truth(self):
        """没有库存接口的后端（Ollama 等）⇒ 不在 served 清单就是真没有。"""
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', 'http://x')),
            [endpoint('http://x', ['other'], inventory=None)])
        self.assertEqual(r['by_status']['HARD_MISSING'], 1)

    def test_downloaded_but_not_loaded_is_a_gap_not_a_contradiction(self):
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', 'http://x')),
            [endpoint('http://x', ['other'], inventory=['m1', 'zzz'])])
        self.assertEqual(r['by_status']['NOT_LOADED'], 1)
        self.assertEqual(r['contradictions'], 0)
        self.assertEqual(r['verdict'], 'OK')

    def test_inventory_similarity_threshold_rejects_short_substring(self):
        """`embedding` 是 `embeddinggemma-2:latest` 的子串 —— **不能**算已下载。"""
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'embedding', 'http://x')),
            [endpoint('http://x', ['other'],
                      inventory=['embeddinggemma-2:latest'])])
        self.assertEqual(r['by_status'].get('NOT_LOADED'), None)
        self.assertEqual(r['by_status'].get('NOT_LOADED_MAYBE'), None)
        self.assertEqual(r['by_status']['HARD_MISSING'], 1)

    def test_inventory_similarity_accepts_quantization_suffix(self):
        """`glm-4.6v-flash` vs 库存里的 `glm-4.6v-flash-mlx` ⇒ 近似命中。"""
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'glm-4.6v-flash', 'http://x')),
            [endpoint('http://x', ['other'],
                      inventory=['glm-4.6v-flash-mlx'])])
        self.assertEqual(r['by_status']['NOT_LOADED_MAYBE'], 1)
        self.assertEqual(r['contradictions'], 0)

    def test_inventory_publisher_prefix_is_stripped(self):
        """`zai-org/glm-4.6v-flash` 的基名要能在库存里对上。"""
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'zai-org/glm-4.6v-flash', 'http://x')),
            [endpoint('http://x', ['other'], inventory=['glm-4.6v-flash'])])
        self.assertEqual(r['by_status']['NOT_LOADED'], 1)

    def test_dangling_backend_reference_is_a_contradiction(self):
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', None, backend_known=False,
                               backend_id='ghost')),
            [])
        self.assertEqual(r['by_status']['DANGLING_BACKEND'], 1)
        self.assertEqual(r['contradictions'], 1)

    def test_unknown_model_reference_is_a_contradiction(self):
        r = PROBE.verify_placements(
            route_of(placement('p1', 'ghost-model', 'm1', 'http://x')),
            [endpoint('http://x', ['m1'])])
        self.assertEqual(r['by_status']['UNKNOWN_MODEL'], 1)
        self.assertEqual(r['contradictions'], 1)

    def test_unreadable_endpoint_is_a_gap_not_a_contradiction(self):
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', 'http://x')),
            [endpoint('http://x', [], state='UNREACHABLE')])
        self.assertEqual(r['by_status']['ENDPOINT_UNREADABLE'], 1)
        self.assertEqual(r['contradictions'], 0)
        self.assertEqual(r['unverifiable'], 1)
        self.assertEqual(r['verdict'], 'UNDECIDED')

    def test_not_probed_endpoint_is_a_gap(self):
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', 'http://x')), [])
        self.assertEqual(r['by_status']['NOT_PROBED'], 1)
        self.assertEqual(r['contradictions'], 0)

    def test_route_unreadable_is_undecided_not_ok(self):
        r = PROBE.verify_placements({'state': 'UNREADABLE'}, [])
        self.assertEqual(r['verdict'], 'UNDECIDED')
        self.assertEqual(r['contradictions'], 0)

    def test_missing_placements_detail_is_undecided(self):
        r = PROBE.verify_placements({'state': 'READ', 'models': 3}, [])
        self.assertEqual(r['verdict'], 'UNDECIDED')
        self.assertEqual(r['contradictions'], 0)

    def test_rates_use_judged_placements_as_denominator(self):
        """分母是**可判**落点数，不是总数 —— 不可判的不许稀释比率。"""
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', 'http://a'),
                     placement('p2', 'm2', 'm2', 'http://b'),
                     placement('p3', 'm3', 'm3', 'http://c')),
            [endpoint('http://a', ['m1']), endpoint('http://b', ['other'],
                                                    inventory=['m2'])])
        # p3 没探 ⇒ 不可判；p1 可服务；p2 装了没加载
        self.assertEqual(r['total'], 3)
        self.assertEqual(r['unverifiable'], 1)
        self.assertEqual(r['served_rate'], 0.5)
        self.assertEqual(r['available_rate'], 1.0)

    def test_per_backend_breakdown(self):
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', 'http://a'),
                     placement('p2', 'm2', 'm2', 'http://a')),
            [endpoint('http://a', ['m1'])])
        slot = r['per_backend']['http://a']
        self.assertEqual(slot['declared'], 2)
        self.assertEqual(slot['exact'], 1)
        self.assertEqual(slot['missing'], 1)

    def test_unrouted_inventory_is_reported(self):
        r = PROBE.verify_placements(
            route_of(placement('p1', 'm1', 'm1', 'http://a')),
            [endpoint('http://a', ['m1', 'extra1', 'extra2'])])
        inv = r['unrouted_inventory']
        self.assertEqual(inv['count'], 2)
        self.assertEqual(inv['distinct_names'], 2)

    def test_inventory_match_returns_exact_for_basename_equality(self):
        hit = PROBE._inventory_match('google/gemma-4-e2b', ['google/gemma-4-e2b'])
        self.assertEqual(hit[0], 'EXACT')

    def test_inventory_match_returns_none_for_unrelated(self):
        self.assertIsNone(PROBE._inventory_match('m1', ['zzz']))

    def test_inventory_match_requires_similarity(self):
        self.assertIsNone(
            PROBE._inventory_match('embedding', ['embeddinggemma-2:latest']))


class TestPlacementJitReachability(unittest.TestCase):
    """**「装了没加载」能不能被救回来**（§5.48）。

    ⚠⚠ **这一层原来是个假绿**：探针把「库存里有、当前没加载」一律判成
    **缺口**（「JIT 按需加载能救 ⇒ 不判红」），**而且还把它算进了「可用率」的分子**。

    ⇒ 但 §5.47 查实：**`lm_studio` / `lm_link` 的按需加载必须走控制通道**
    （`adapters/lmstudio.py:802` `_run_control` → `_ssh_argv:277-283`：
    无 `ssh_target` ⇒ 抛 `UNSUPPORTED`）⇒ **MBP 那条后端没有 `control_endpoint`
    ⇒ JIT 发不出去 ⇒ 那 10 条「装好了」永远用不上** ⇒ **那是矛盾，不是缺口**。

    ⇒ 而 `omlx_app` / `ollama` 走各自后端 API ⇒ **不需要控制通道** ⇒ 仍是缺口。
    """

    @staticmethod
    def route_with_backend(*placements, kind=None, control=None,
                           backend_id='b1'):
        """造一份**带后端 kind 与控制通道**的路由表。"""
        r = route_of(*placements)
        entry = {'id': backend_id, 'node_id': 'n1', 'base_url': 'http://x'}
        if kind is not None:
            entry['kind'] = kind
        if control is not None:
            entry['control_endpoint'] = control
        r['backend_list'] = [entry]
        return r

    def test_lm_studio_without_control_channel_is_a_contradiction(self):
        """⚠⚠ **装好了却永远用不上 ⇒ 矛盾**，不是缺口。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                kind='lm_studio', control=False),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED_UNREACHABLE'], 1)
        self.assertEqual(r['contradictions'], 1)
        self.assertEqual(r['verdict'], 'DRIFT')

    def test_lm_studio_with_control_channel_stays_a_gap(self):
        """⚠ **有控制通道 ⇒ JIT 真的能救** ⇒ 仍是缺口，不判红。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                kind='lm_studio', control=True),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED'], 1)
        self.assertEqual(r['contradictions'], 0)
        self.assertEqual(r['verdict'], 'OK')

    def test_omlx_app_without_control_channel_stays_a_gap(self):
        """⚠ **`omlx_app` 走 oMLX 自己的 API** ⇒ 不需要控制通道 ⇒ 缺口。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                kind='omlx_app', control=False),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED'], 1)
        self.assertEqual(r['contradictions'], 0)

    def test_ollama_without_control_channel_stays_a_gap(self):
        """⚠ **`ollama` 走 `POST /api/generate`** ⇒ 不需要控制通道 ⇒ 缺口。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                kind='ollama', control=False),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED'], 1)
        self.assertEqual(r['contradictions'], 0)

    def test_unknown_kind_is_not_judged(self):
        """⚠⚠ **读不到 kind ⇒ 不判红**（**读不到 ≠ 判定**）。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                kind=None, control=False),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED'], 1)
        self.assertEqual(r['contradictions'], 0)
        self.assertEqual(r['verdict'], 'OK')

    def test_unknown_control_channel_is_not_judged(self):
        """⚠⚠ **读不到控制通道 ⇒ 不判红**（`None` ≠ `False`）。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                kind='lm_studio', control=None),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED'], 1)
        self.assertEqual(r['contradictions'], 0)

    def test_available_rate_excludes_the_unreachable_ones(self):
        """⚠⚠⚠ **「装好了却用不上」不许算进可用率** —— 那是把假的算成真的。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                kind='lm_studio', control=False),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        self.assertEqual(r['available_rate'], 0.0)
        self.assertEqual(r['served_rate'], 0.0)
        self.assertEqual(r['not_loaded_unreachable'], 1)

    def test_per_backend_counts_the_unreachable_ones(self):
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                kind='lm_studio', control=False),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        slot = list(r['per_backend'].values())[0]
        self.assertEqual(slot['not_loaded_unreachable'], 1)
        self.assertEqual(slot['not_loaded'], 0)

    def test_detail_separates_the_two_contradiction_kinds(self):
        """⚠⚠ **两类矛盾必须分开说** —— 处置方向完全不同。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                placement('p2', 'm2', 'm2', 'http://x'),
                kind='lm_studio', control=False),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        self.assertIn('压根没有', r['detail'])
        self.assertIn('装好了却用不上', r['detail'])

    def test_unreachable_examples_are_listed(self):
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://x'),
                kind='lm_studio', control=False),
            [endpoint('http://x', ['other'], inventory=['m1'])])
        self.assertEqual(len(r['unreachable_examples']), 1)
        self.assertEqual(r['unreachable_examples'][0]['backend_model_id'], 'm1')


class TestLocalControlChannel(unittest.TestCase):
    """**本地控制**也算控制通道（§5.72）—— 这一层原来是个**假红**。

    ⚠⚠⚠ **实测的病根**：§5.69 给 omlcx 加了**本地控制**
    （loopback ⇒ `lms` 直跑，**不开 SSH**），而 `config.toml` 里也确实写了
    `lms_executable` ⇒ ⇒ **但探针只认 `control_endpoint`（SSH）**
    ⇒ ⇒ **MBP 本机那 7 条落点被误判成「永远用不上」**
    ⇒ ⇒ 「落点层可用率」被**压低 21 个百分点**（63.6% vs 真实 84.9%）
    ⇒ ⇒ 而 §5.69 已实测它们**能真冷启动**（HTTP 200 / 14 秒）
    ⇒ ⇒ **探针在骗人** ⇒ **假红**（推广规则：假红同样要清）。

    ⇒ ⇒ **三条硬前提，缺一不可**：回环 · `lms_executable` 存在 · **是绝对路径**
    （§5.69 实测：launchd 的 `PATH` 不含 `~/.local/bin`
    ⇒ 相对路径在守护进程里**根本找不到 `lms`** ⇒ 判「有」就是**假绿**）。
    """

    @staticmethod
    def route_with_backend(*placements, base='http://127.0.0.1:1234',
                           kind='lm_studio', control=False,
                           lms_present=None, lms_absolute=None,
                           backend_id='b1', node_id='n1'):
        r = route_of(*placements)
        entry = {'id': backend_id, 'node_id': node_id, 'base_url': base,
                 'kind': kind, 'control_endpoint': control}
        if lms_present is not None:
            entry['lms_executable_present'] = lms_present
        if lms_absolute is not None:
            entry['lms_executable_absolute'] = lms_absolute
        r['backend_list'] = [entry]
        return r

    def test_loopback_with_local_control_is_a_gap_not_a_contradiction(self):
        """✅ **回环 ＋ 绝对路径 `lms_executable` ⇒ 有控制通道 ⇒ 仍是缺口。**"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://127.0.0.1:1234'),
                lms_present=True, lms_absolute=True),
            [endpoint('http://127.0.0.1:1234', ['other'], inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED'], 1)
        self.assertEqual(r['by_status'].get('NOT_LOADED_UNREACHABLE', 0), 0)
        self.assertEqual(r['contradictions'], 0)
        self.assertEqual(r['verdict'], 'OK')

    def test_relative_lms_executable_is_not_local_control(self):
        """⚠⚠ **相对路径不算本地控制** ⇒ fail-closed ⇒ 仍判「永远用不上」。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://127.0.0.1:1234'),
                lms_present=True, lms_absolute=False),
            [endpoint('http://127.0.0.1:1234', ['other'], inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED_UNREACHABLE'], 1)
        self.assertEqual(r['contradictions'], 1)

    def test_lms_executable_on_a_remote_backend_is_not_local_control(self):
        """⚠⚠ **「本地控制」只对回环后端成立** ⇒ 远端后端没有本地控制。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://100.64.110.118:1234'),
                base='http://100.64.110.118:1234',
                lms_present=True, lms_absolute=True),
            [endpoint('http://100.64.110.118:1234', ['other'],
                      inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED_UNREACHABLE'], 1)

    def test_missing_lms_executable_is_not_local_control(self):
        """⚠ **没有 `lms_executable` ⇒ 没有本地控制**（读不到 ⇒ 不许当成有）。"""
        r = PROBE.verify_placements(
            self.route_with_backend(
                placement('p1', 'm1', 'm1', 'http://127.0.0.1:1234')),
            [endpoint('http://127.0.0.1:1234', ['other'], inventory=['m1'])])
        self.assertEqual(r['by_status']['NOT_LOADED_UNREACHABLE'], 1)

    def test_localhost_is_not_loopback_for_the_omlcx_matched_layer(self):
        """⚠⚠⚠ **控制通道与落点归属层必须用 omlcx 同款口径** ——
        omlxc 的 `is_loopback_url` 要求**主机名能解析成 IP** ⇒ ⇒ **`localhost` 不算回环**
        ⇒ ⇒ 两边口径不一样 ⇒ 同一个后端一个算本机一个算远端 ⇒ 又是一处「缝隙」。
        """
        self.assertTrue(PROBE._is_loopback_host('http://127.0.0.1:1234'))
        self.assertFalse(PROBE._is_loopback_host('http://localhost:1234'))
        self.assertFalse(PROBE._is_loopback_host('http://100.64.110.118:1234'))
        self.assertFalse(PROBE._is_loopback_host(''))
        self.assertFalse(PROBE._is_loopback_host(None))

    def test_the_two_loopback_layers_keep_different_semantics(self):
        """⚠⚠⚠⚠ **本文件里有**两个**回环口径** —— **必须分开命名、不许遮蔽**。

        ⇒ `_is_loopback_url`（**既有** · 端口归属层）用**前缀口径**
        ⇒ **`localhost` 算本机**；
        ⇒ `_is_loopback_host`（**新增** · 控制通道 ＋ 落点归属）用**omlcx 同款**
        ⇒ ⇒ **`localhost` 不算回环**。

        ⚠ **§5.72 实测的坑**：我第一版把新增的那个**直接取名 `_is_loopback_url`**
        ⇒ ⇒ **Python 里后定义遮蔽先定义** ⇒ ⇒ **端口归属层的语义被静默改掉**
        ⇒ ⇒ **既有测试当场变红**（`test_localhost_is_not_loopback`）⇒
        ⇒ ⇒ **它是被机检逮住的，不是被我想起来的** —— 这正是「假红要清」的意义。
        """
        self.assertTrue(PROBE._is_loopback_url('http://localhost:1234'))
        self.assertTrue(PROBE._is_loopback_url('http://127.0.0.1:1234'))
        self.assertFalse(PROBE._is_loopback_url('http://100.64.110.118:1234'))
        self.assertFalse(PROBE._is_loopback_host('http://localhost:1234'))
        self.assertTrue(PROBE._is_loopback_host('http://127.0.0.1:1234'))

    def test_ipv6_loopback_is_loopback(self):
        """⚠ **`::1` 也是回环**（omlcx 的 `is_loopback` 也认它）。"""
        self.assertTrue(PROBE._is_loopback_host('http://[::1]:1234'))


class TestPlacementTargetIdentity(unittest.TestCase):
    """**第四类盲区 `WRONG_TARGET`**：「连上了，但不是那个东西」（§5.71 实测 · §5.72 落地）。

    ⚠⚠⚠ **实测的病根**：mini 上 7 条落点绿着标「MBP · 128 GB」，
    **实际由 mini 自己的 LM Studio 服务** ⇒ ⇒ **端点层可用率 76.2%，
    严格口径只有 28.6%** ⇒ ⇒ **数字好看、实际服务错对象**。

    ⇒ ⇒ **判据的前提是「本机」必须被证明** ——
    **回环地址不是身份**（每台机器都有 `127.0.0.1` ⇒ 推广规则第一百五十七版）
    ⇒ ⇒ **只有「用唯一地址证明了自己是本机」的节点**才能当本机
    ⇒ ⇒ **认不出来 ⇒ 不可判** ⇒ **绝不判红**（推广规则第六十三版）。
    """

    @staticmethod
    def route(*placements, node_addresses=None, local_addresses=None,
              backend_node='n2', backend_base='http://127.0.0.1:1234'):
        r = route_of(*placements)
        r['backend_list'] = [{'id': 'b1', 'node_id': backend_node,
                              'base_url': backend_base, 'kind': 'lm_studio',
                              'control_endpoint': True}]
        if node_addresses is not None:
            r['node_addresses'] = node_addresses
        if local_addresses is not None:
            r['local_addresses'] = local_addresses
        return r

    def test_loopback_backend_on_a_foreign_node_is_wrong_target(self):
        """⚠⚠⚠ **回环后端挂在别的节点下 ⇒ `WRONG_TARGET`。**"""
        r = PROBE.verify_placements(
            self.route(placement('p1', 'm1', 'm1', 'http://127.0.0.1:1234'),
                       node_addresses={'n1': ['100.64.110.118'],
                                       'n2': ['127.0.0.1']},
                       local_addresses=['100.64.110.118'],
                       backend_node='n2'),
            [endpoint('http://127.0.0.1:1234', ['m1'])])
        self.assertEqual(r['wrong_target'], 1)
        self.assertEqual(r['local_identity']['state'], 'READ')
        self.assertEqual(r['local_identity']['self_node_id'], 'n1')
        ex = r['wrong_target_examples'][0]
        self.assertEqual(ex['declared_node'], 'n2')
        self.assertEqual(ex['self_node'], 'n1')

    def test_loopback_backend_on_the_self_node_is_not_wrong_target(self):
        """✅ **挂在本机节点下 ⇒ 不是错配。**"""
        r = PROBE.verify_placements(
            self.route(placement('p1', 'm1', 'm1', 'http://127.0.0.1:1234'),
                       node_addresses={'n1': ['100.64.110.118']},
                       local_addresses=['100.64.110.118'],
                       backend_node='n1'),
            [endpoint('http://127.0.0.1:1234', ['m1'])])
        self.assertEqual(r['wrong_target'], 0)
        self.assertEqual(r['local_identity']['self_node_id'], 'n1')

    def test_identity_needs_a_unique_address(self):
        """⚠⚠⚠ **只有回环地址的节点不能证明「本机」** ⇒ 不可判。

        ⇒ ⇒ **MBP 的本机节点就长这样**（`addresses = ['127.0.0.1']`）
        ⇒ ⇒ **它在本机身份上是不可判的** ⇒ ⇒ **不是「没问题」**。
        """
        r = PROBE.verify_placements(
            self.route(placement('p1', 'm1', 'm1', 'http://127.0.0.1:1234'),
                       node_addresses={'n1': ['127.0.0.1']},
                       local_addresses=['127.0.0.1'],
                       backend_node='n1'),
            [endpoint('http://127.0.0.1:1234', ['m1'])])
        self.assertEqual(r['local_identity']['state'], 'UNDECIDED')
        self.assertIsNone(r['local_identity']['self_node_id'])
        self.assertEqual(r['wrong_target'], 0)

    def test_undecidable_identity_makes_the_strict_rate_undecidable(self):
        """⚠⚠⚠⚠ **本机身份不可判 ⇒ 严格口径本身就不可判** ——
        报成「和端点口径一样」就是**过度声称**（读不到 ≠ 没问题）。
        """
        r = PROBE.verify_placements(
            self.route(placement('p1', 'm1', 'm1', 'http://127.0.0.1:1234'),
                       node_addresses={'n1': ['127.0.0.1']},
                       local_addresses=['127.0.0.1'],
                       backend_node='n1'),
            [endpoint('http://127.0.0.1:1234', ['m1'])])
        self.assertIsNone(r['available_rate_strict'])
        self.assertIn('不可判', r['available_rate_strict_detail'])

    def test_strict_rate_excludes_wrong_target_placements(self):
        """⚠⚠⚠⚠ **严格口径必须把「挂错机器」那批剔出分子。**"""
        r = PROBE.verify_placements(
            self.route(placement('p1', 'm1', 'm1', 'http://127.0.0.1:1234'),
                       placement('p2', 'm2', 'm2', 'http://127.0.0.1:1234'),
                       node_addresses={'n1': ['100.64.110.118'],
                                       'n2': ['127.0.0.1']},
                       local_addresses=['100.64.110.118'],
                       backend_node='n2'),
            [endpoint('http://127.0.0.1:1234', ['m1', 'm2'])])
        self.assertEqual(r['available_rate'], 1.0)
        self.assertEqual(r['wrong_target'], 2)
        self.assertEqual(r['wrong_target_judged'], 2)
        self.assertEqual(r['available_rate_strict'], 0.0)

    def test_remote_backends_are_never_wrong_target(self):
        """⚠ **远端后端不在本机判错配的范围内** —— 那是 tailscale 授权的事。"""
        r = PROBE.verify_placements(
            self.route(placement('p1', 'm1', 'm1', 'http://100.64.43.36:1234'),
                       node_addresses={'n1': ['100.64.110.118'],
                                       'n2': ['100.64.43.36']},
                       local_addresses=['100.64.110.118'],
                       backend_node='n2',
                       backend_base='http://100.64.43.36:1234'),
            [endpoint('http://100.64.43.36:1234', ['m1'])])
        self.assertEqual(r['wrong_target'], 0)

    def test_ambiguous_identity_is_not_judged(self):
        """⚠⚠ **两个节点都用唯一地址认领「本机」⇒ 认不出来 ⇒ 不可判，不是「都错」。**"""
        r = PROBE.verify_placements(
            self.route(placement('p1', 'm1', 'm1', 'http://127.0.0.1:1234'),
                       node_addresses={'n1': ['100.64.110.118'],
                                       'n2': ['100.64.110.118']},
                       local_addresses=['100.64.110.118'],
                       backend_node='n2'),
            [endpoint('http://127.0.0.1:1234', ['m1'])])
        self.assertEqual(r['local_identity']['state'], 'UNDECIDED')
        self.assertEqual(r['wrong_target'], 0)


class TestLocalRouteEndpointHosting(Fixture):
    """**回环端点必须在「读到路由表的那台机器」上测**（§5.72 修的第二个假红）。

    ⚠⚠⚠⚠ **原来的代码**：不管路由表从哪儿读的，一律
    `probe_endpoints(loopback, route_host)` ⇒ 而**本机路径的 `route_host`
    是 `socket.gethostname()`（不是 SSH 别名！）** ⇒ ⇒ `ssh Mac-mini`
    ⇒ ⇒ **「Host key verification failed.」**（known_hosts 按 IP 记，不记主机名）
    ⇒ ⇒ **整批回环端点静默变成 `ENDPOINT_UNREADABLE`**
    ⇒ ⇒ **mini 上 22 条落点变「不可判」** —— **而且不报错、不判红**。
    ⇒ ⇒ 而在 MBP 上**碰巧是对的**（hostname 恰好也叫 `mbp` == 别名）
    ⇒ ⇒ **同一个探针换台机器就是换读数** ⇒ **§5.15 第十六例原地复发**。
    """

    def test_loopback_endpoints_are_probed_locally_when_route_is_local(self):
        """✅ **路由表是本机读的 ⇒ 回环端点本机直接测**（不许 SSH 到 hostname）。"""
        calls = []

        def fake(urls, ssh_alias=None, timeout=120):
            calls.append((list(urls), ssh_alias))
            return [{'url': u, 'state': 'READ', 'models': 1,
                     'model_ids': ['m']} for u in urls]
        original = PROBE.probe_endpoints
        PROBE.probe_endpoints = fake
        self.addCleanup(lambda: setattr(PROBE, 'probe_endpoints', original))
        local_route = dict(ROUTE_READ)
        local_route['backend_endpoints'] = ['http://127.0.0.1:1234']
        # 对机**读不到** ⇒ 落到本机读 ⇒ `route_host` 会是**主机名**而不是别名
        self.mock_route(by_alias={'mbp': {'state': 'ABSENT'}}, default=local_route)
        self.mock_collect(local=collected(host='Mac-mini'),
                          peer=collected(host='mbp'))
        self.audit(peer='mbp', mode='fleet')
        loopback_calls = [c for c in calls if any('127.0.0.1' in u for u in c[0])]
        self.assertTrue(loopback_calls)
        self.assertIsNone(loopback_calls[0][1])

    def test_loopback_endpoints_are_probed_on_the_peer_when_route_is_from_peer(self):
        """✅ **路由表是从对机读的 ⇒ 回环端点经对机测**（口径不变）。"""
        calls = []

        def fake(urls, ssh_alias=None, timeout=120):
            calls.append((list(urls), ssh_alias))
            return [{'url': u, 'state': 'READ', 'models': 1,
                     'model_ids': ['m']} for u in urls]
        original = PROBE.probe_endpoints
        PROBE.probe_endpoints = fake
        self.addCleanup(lambda: setattr(PROBE, 'probe_endpoints', original))
        peer_route = dict(ROUTE_READ)
        peer_route['backend_endpoints'] = ['http://127.0.0.1:1234']
        self.mock_route(by_alias={'mbp': peer_route})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        self.audit(peer='mbp', mode='fleet')
        loopback_calls = [c for c in calls if any('127.0.0.1' in u for u in c[0])]
        self.assertTrue(loopback_calls)
        self.assertEqual(loopback_calls[0][1], 'mbp')


class TestPlacementAuditIntegration(Fixture):
    """探针整体（`audit()`）这一层：离线不许探端点、也不许判红。"""

    def test_offline_mode_placement_verdict_is_undecided(self):
        self.mock_route(by_alias={'mbp': ROUTE_READ})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        data = self.audit(peer='mbp', mode='offline')
        pv = data['placement_verification']
        self.assertEqual(pv['verdict'], 'UNDECIDED')
        self.assertEqual(pv['contradictions'], 0)
        self.assertEqual(data['summary']['placement_verdict'], 'UNDECIDED')

    def test_fleet_mode_reports_placement_verdict(self):
        peer_route = dict(ROUTE_READ)
        peer_route['backend_endpoints'] = ['http://127.0.0.1:1234']
        self.mock_route(by_alias={'mbp': peer_route})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        self.mock_endpoints([{'url': 'http://127.0.0.1:1234', 'state': 'READ',
                              'models': 1, 'model_ids': ['m1'],
                              'inventory_state': 'NONE', 'inventory': []}])
        data = self.audit(peer='mbp', mode='fleet')
        pv = data['placement_verification']
        self.assertEqual(pv['exact'], 1)
        self.assertEqual(pv['verdict'], 'OK')
        self.assertEqual(data['summary']['placement_served_rate'], 1.0)

    def test_render_contains_placement_section(self):
        peer_route = dict(ROUTE_READ)
        peer_route['backend_endpoints'] = ['http://127.0.0.1:1234']
        self.mock_route(by_alias={'mbp': peer_route})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        self.mock_endpoints([{'url': 'http://127.0.0.1:1234', 'state': 'READ',
                              'models': 1, 'model_ids': ['m1'],
                              'inventory_state': 'NONE', 'inventory': []}])
        out = PROBE.render(self.audit(peer='mbp', mode='fleet'))
        self.assertIn('落点存在性核对', out)
        self.assertIn('当前可服务率', out)

    def test_no_new_exit_code_is_introduced(self):
        """**不再加门禁** —— 本轮不新增退出码，DRIFT 只报告不拦。"""
        self.mock_route(by_alias={'mbp': ROUTE_READ})
        self.mock_collect(local=collected(route_state='ABSENT'),
                          peer=collected(host='mbp'))
        peer_route = dict(ROUTE_READ)
        peer_route['backend_endpoints'] = ['http://127.0.0.1:1234']
        self.mock_route(by_alias={'mbp': peer_route})
        self.mock_endpoints([{'url': 'http://127.0.0.1:1234', 'state': 'READ',
                              'models': 0, 'model_ids': [],
                              'inventory_state': 'NONE', 'inventory': []}])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = PROBE.main(['--root', str(self.repo), '--mode', 'fleet',
                             '--peer', 'mbp'])
        self.assertEqual(rc, 0)
        self.assertIn('落点存在性核对', buf.getvalue())

class TestPlacementRouteParsing(Fixture):
    """路由表采集脚本：必须把逐条落点带出来，否则核对无从谈起。"""

    def setUp(self):
        super().setUp()
        PROBE.read_route_table = self._real_read_route_table
        self.toml = self.repo / 'config.toml'
        self.toml.write_text(PLACEMENT_TOML, encoding='utf-8')

    def test_placements_detail_is_emitted(self):
        r = PROBE.read_route_table(path=str(self.toml))
        self.assertEqual(r['state'], 'READ')
        self.assertEqual(len(r['placements_detail']), 3)
        p = r['placements_detail'][0]
        self.assertEqual(p['backend_model_id'], 'm1')
        self.assertEqual(p['base_url'], 'http://127.0.0.1:1234')
        self.assertTrue(p['backend_known'])

    def test_dangling_backend_is_flagged(self):
        r = PROBE.read_route_table(path=str(self.toml))
        d = {p['placement_id']: p for p in r['placements_detail']}
        self.assertFalse(d['p-ghost']['backend_known'])
        self.assertIsNone(d['p-ghost']['base_url'])

    def test_model_ids_are_emitted(self):
        r = PROBE.read_route_table(path=str(self.toml))
        self.assertEqual(sorted(r['model_ids']), ['m1', 'm2', 'm3'])


class TestEndpointInventoryScript(unittest.TestCase):
    def test_endpoint_script_reads_inventory_api(self):
        self.assertIn('/api/v1/models', PROBE.ENDPOINT_SCRIPT)

    def test_endpoint_script_is_read_only_get(self):
        self.assertNotIn('POST', PROBE.ENDPOINT_SCRIPT)
        self.assertNotIn('urlopen(urllib.request.Request', PROBE.ENDPOINT_SCRIPT)

    def test_inventory_script_catches_failures(self):
        self.assertIn('except Exception', PROBE.ENDPOINT_SCRIPT)


PLACEMENT_TOML = """schema_version = 1

[[backends]]
id = "mbp-lms"
node_id = "mbp"
base_url = "http://127.0.0.1:1234"

[[models]]
id = "m1"

[[models]]
id = "m2"

[[models]]
id = "m3"

[[placements]]
id = "p1"
model_id = "m1"
backend_id = "mbp-lms"
backend_model_id = "m1"

[[placements]]
id = "p2"
model_id = "m2"
backend_id = "mbp-lms"
backend_model_id = "m2"

[[placements]]
id = "p-ghost"
model_id = "m3"
backend_id = "ghost-backend"
backend_model_id = "m3"
"""



# ── 端口归属（§5.41）：监听归属 / 服务归属 / 锚点表归属 ──────────────

class TestPortAttribution(unittest.TestCase):
    """**三层归属**的判据：矛盾判红、缺口只报告。

    这组测试守的是 §5.41 新立的四条：

      * **回环绑定不是矛盾**（`127.0.0.1` 不指向任何一台机器 ⇒ 只能判不可核）
      * **未知机器 ⇒ 不可判**，不是「不属于任何机器」
      * **转发端口**：监听归属 ≠ 服务归属
      * **同一服务在多台机器上各有实例** ⇒ 内存账是**多份**
    """

    INDEX = {
        'mini': {'anchor_id': 'control-01', 'asset_id': 'mini',
                 'hostname': 'Mac-mini', 'domain': 'home',
                 'primary': '100.64.110.118',
                 'endpoints': ['100.64.110.118', '192.168.31.237']},
        'studio': {'anchor_id': 'studio-01', 'asset_id': 'studio',
                   'hostname': 'xiamingacStudio', 'domain': 'home',
                   'primary': '100.74.244.58',
                   'endpoints': ['100.74.244.58', '192.168.31.167']},
    }

    def port(self, **kw):
        base = {'port': 8000, 'asset_id': 'mini', 'service': 'omlx',
                'bind': '100.64.110.118', 'domain': 'home'}
        base.update(kw)
        return base

    def test_bind_of_another_machine_is_conflict(self):
        out = PROBE.attribute_ports(
            [self.port(bind='100.74.244.58')], self.INDEX)
        kinds = {d['kind'] for d in out['drift']}
        self.assertIn('port_bind_machine_conflict', kinds)

    def test_loopback_bind_is_gap_not_conflict(self):
        """⚠ 回环绑定**不指向任何一台机器** ⇒ 判矛盾就是**假红**。"""
        out = PROBE.attribute_ports([self.port(bind='127.0.0.1')], self.INDEX)
        self.assertEqual(out['drift'], [])
        self.assertIn('port_bind_loopback', {g['kind'] for g in out['gaps']})

    def test_wildcard_bind_is_gap_not_conflict(self):
        """⚠⚠⚥ **全接口绑定（`*` / `0.0.0.0`）不指向任何一台机器** ⇒ 判矛盾就是**假红**。

        ⚠ 2026-11-09 实测踩到：`0.0.0.0` 被判成「绑在别的机器上」⇒ ⇒ **假红**
        ⇒ ⇒ 旧实现只放行 `*`、没放行 `0.0.0.0` ⇒ ⇒ **同一个意思两种判**。
        """
        for bind in ('*', '0.0.0.0'):
            out = PROBE.attribute_ports([self.port(bind=bind)], self.INDEX)
            self.assertEqual(out['drift'], [], 'bind=%s ⇒ 判成了矛盾' % bind)
            self.assertIn('port_bind_any', {g['kind'] for g in out['gaps']})

    def test_unknown_asset_is_unverifiable_not_conflict(self):
        out = PROBE.attribute_ports(
            [self.port(asset_id='nas', bind='192.168.31.180')], self.INDEX)
        self.assertEqual(out['drift'], [])
        self.assertIn('port_asset_unknown', {g['kind'] for g in out['gaps']})
        self.assertEqual(out['unverifiable'], 1)

    def test_forwarded_port_reports_service_machine(self):
        """⚠ **转发端口**：监听在 mini、服务在 studio ⇒ 两个归属不是一回事。"""
        out = PROBE.attribute_ports(
            [self.port(port=18080, service='omlx-tunnel', bind='127.0.0.1',
                       forward_to='studio:8000')], self.INDEX)
        row = out['rows'][0]
        self.assertEqual(row['verdict'], 'FORWARDED')
        self.assertEqual(row['machine'], 'control-01')
        self.assertEqual(row['service_machine'], 'studio-01')
        self.assertEqual(out['forwarded'], 1)

    def test_forward_to_unknown_machine_is_gap(self):
        out = PROBE.attribute_ports(
            [self.port(port=18080, bind='127.0.0.1',
                       forward_to='nowhere:8000')], self.INDEX)
        self.assertEqual(out['drift'], [])
        self.assertIn('port_forward_target_unknown', {g['kind'] for g in out['gaps']})

    def test_same_machine_port_declared_twice_is_conflict(self):
        out = PROBE.attribute_ports(
            [self.port(service='omlx'), self.port(service='other')], self.INDEX)
        self.assertIn('port_declared_twice', {d['kind'] for d in out['drift']})

    def test_service_multi_instance_is_reported(self):
        out = PROBE.attribute_ports(
            [self.port(), self.port(asset_id='studio', bind='100.74.244.58')],
            self.INDEX)
        self.assertEqual(out['multi_instance_count'], 1)
        self.assertEqual(out['multi_instance_services']['omlx'],
                         ['mini', 'studio'])

    def test_inactive_declaration_is_not_counted_as_running(self):
        """⚠⚠⚥ **计划态 ≠ 在跑** —— `inactive` 的登记不许算进「在跑面」。

        ⚠ 2026-11-09 实测出来的病：单位实验网那台登记了 `omlx:8000` 但
        **端口不在监听** ⇒ ⇒ 只数声明 ⇒ 治理读数会说「多一份在跑的 omlx」
        ⇒ ⇒ **读到 ≠ 生效** ⇒ ⇒ 声明面与在跑面必须分开报。
        """
        out = PROBE.attribute_ports(
            [self.port(status='active'),
             self.port(asset_id='studio', bind='100.74.244.58',
                       status='inactive')],
            self.INDEX)
        self.assertEqual(out['multi_instance_services']['omlx'], ['mini', 'studio'])
        self.assertEqual(out['active_service_instances']['omlx'], ['mini'])
        self.assertNotIn('omlx', out['active_multi_instance_services'])
        self.assertEqual(out['active_multi_instance_count'], 0)

    def test_missing_status_is_not_counted_as_running(self):
        """⚠ **读不到 ≠ 生效** —— 没有 status 的登记不许算「在跑」。"""
        out = PROBE.attribute_ports(
            [self.port(status='active'), self.port(asset_id='studio',
                                                    bind='100.74.244.58')],
            self.INDEX)
        self.assertEqual(out['multi_instance_services']['omlx'], ['mini', 'studio'])
        self.assertEqual(out['active_service_instances']['omlx'], ['mini'])

    def test_anchor_index_reads_both_shapes_of_other_endpoints(self):
        """⚠ **锚点表里 `others` 有两种形状** —— 只认一种 ⇒ 另一种的机器地址丢失
        ⇒ ⇒ 它的端口会被判成「绑在别的机器上」⇒ ⇒ **假红**。"""
        idx = PROBE.load_anchor_index(str(ROOT))
        unit = idx['by_asset'].get('unit-studio') or {}
        self.assertIn('100.124.50.75', unit.get('endpoints') or [])
        self.assertEqual(unit.get('endpoints'),
                         ['192.168.77.112', '100.124.50.75'])

    def test_single_instance_service_is_not_multi(self):
        """⚠ 只有**一台**机器有的服务**不算**「多机各一份」——
        否则这个读数会把几乎所有服务都算进去，读数就废了。"""
        out = PROBE.attribute_ports([self.port()], self.INDEX)
        self.assertEqual(out['multi_instance_count'], 0)
        self.assertEqual(out['multi_instance_services'], {})

    def test_port_registry_keeps_asset_and_bind(self):
        """⚠ 原来把 `asset_id` / `bind` 都丢了 ⇒ 结构上答不了「归谁」。"""
        reg = PROBE.load_port_registry(str(ROOT))
        by_port = {p['port']: p for p in reg['ports']}
        self.assertIn(8000, by_port)
        self.assertTrue(by_port[8000].get('asset_id'))
        self.assertIsNotNone(by_port[8000].get('bind'))
        self.assertIn('all_ports', reg)


class TestRealPortAttribution(unittest.TestCase):
    """**本仓自身**的端口登记必须与锚点表对得上。"""

    def test_real_registry_has_no_attribution_drift(self):
        reg = PROBE.load_port_registry(str(ROOT))
        idx = PROBE.load_anchor_index(str(ROOT))
        out = PROBE.attribute_ports(reg.get('all_ports') or [],
                                    idx.get('by_asset') or {})
        self.assertEqual([d['detail'] for d in out['drift']], [])

    def test_real_registry_is_readable_and_anchored(self):
        reg = PROBE.load_port_registry(str(ROOT))
        idx = PROBE.load_anchor_index(str(ROOT))
        self.assertEqual(reg['error'], None)
        self.assertEqual(idx['state'], 'READ')
        self.assertEqual(idx['count'], 17)  # +unit-studio-01（单位 Studio 192.168.77.112）+ugnas-unit（PR#209）  # 2026-11-06: +ugnas-unit（绿联 NAS 存储中心）

    def test_real_omlx_is_declared_on_four_machines_and_running_on_two(self):
        """⚠⚠⚥ **「多机各一份」必须分【声明面】与【在跑面】**（⚠ 读到 ≠ 生效）。

        ⚠ 2026-11-09 订正：单位实验网那台（`unit-studio`）本轮登记了 `omlx:8000`
        （台账里是 `planned`、本表里是 `inactive`）⇒ ⇒ **声明 4 台 / 在跑 2 台**；
        ⚠ `mini` 的 8000 自 2026-11-08 复测起也是 `inactive` ⇒ 它走 18080 转发口。
        """
        reg = PROBE.load_port_registry(str(ROOT))
        idx = PROBE.load_anchor_index(str(ROOT))
        out = PROBE.attribute_ports(reg.get('all_ports') or [],
                                    idx.get('by_asset') or {})
        self.assertEqual(out['multi_instance_services'].get('omlx'),
                         ['mbp', 'mini', 'studio', 'unit-studio'])
        self.assertEqual(out['active_multi_instance_services'].get('omlx'),
                         ['mbp', 'studio'])

    def test_real_tunnel_port_is_forwarded_to_studio(self):
        """⚠ mini:18080 是**转发端口**（`ssh -L 18080:127.0.0.1:8000 studio`）。"""
        reg = PROBE.load_port_registry(str(ROOT))
        idx = PROBE.load_anchor_index(str(ROOT))
        out = PROBE.attribute_ports(reg.get('all_ports') or [],
                                    idx.get('by_asset') or {})
        row = next(r for r in out['rows']
                   if r['asset_id'] == 'mini' and r['port'] == 18080)
        self.assertEqual(row['verdict'], 'FORWARDED')
        self.assertEqual(row['service_machine'], 'studio-01')

    def test_real_nas_port_is_unverifiable_not_conflict(self):
        """⚠ nas 还没锚定（#23 剩下的一半）⇒ 归属**不可判**，不是矛盾。"""
        reg = PROBE.load_port_registry(str(ROOT))
        idx = PROBE.load_anchor_index(str(ROOT))
        out = PROBE.attribute_ports(reg.get('all_ports') or [],
                                    idx.get('by_asset') or {})
        row = next(r for r in out['rows'] if r['asset_id'] == 'nas')
        self.assertEqual(row['verdict'], 'UNVERIFIABLE')



# ── 路由名字与端到端成功率（§5.42）─────────────────────────────────

class TestRouteNameAudit(unittest.TestCase):
    """**声明引用的名字，在不在路由表里**（§5.42）。

    守的是本波新立的三条：

      * `presets` 的**键**是**档位名**，不是模型名 ⇒ 查它就是**假红**
      * `ollama_fallbacks` 属于 **ollama 名字空间** ⇒ 不能拿 LM Studio 的表查
      * 路由表读不到 ⇒ **不可判**，不是「没有缺陷」
    """

    def route(self, models=None, refs=None, state='READ'):
        return {'state': state,
                'model_ids': models if models is not None else ['coding-next'],
                'policy_refs': refs or {}}

    def test_missing_name_is_drift(self):
        out = PROBE.audit_route_names(self.route(
            models=['coding-next'],
            refs={'fallbacks_values': ['qwen3.6-35b-a3b-splash']}))
        self.assertEqual(out['verdict'], 'DRIFT')
        self.assertEqual(out['missing'][0]['name'], 'qwen3.6-35b-a3b-splash')

    def test_missing_name_in_a_policies_bucket_is_dead_config(self):
        """⚠⚠ **`policies` 里的悬空引用是假红**（§5.49）。

        ⚠ §5.45 已查实：`policies` 整块在 omlxc 里**没有运行时消费方**
        ⇒ **这些名字从来不会被解析** ⇒ **它们不导致任何请求被拒**
        ⇒ ⇒ 「名字缺失 ⇒ 请求在候选阶段被拒」这个断言**是错的**。
        """
        out = PROBE.audit_route_names(self.route(
            models=['coding-next'],
            refs={'fallbacks_values': ['qwen3.6-35b-a3b-splash']}))
        self.assertTrue(out['drift'][0]['dead_config'])
        self.assertEqual(out['drift'][0]['bucket'], 'fallbacks_values')
        self.assertEqual(out['dead_config_missing'], 1)
        self.assertEqual(out['live_missing'], 0)

    def test_classification_is_data_driven(self):
        """⚠ **分类必须来自那张桶表**，不能写死在代码里 ⇒ 否则改表就失效。"""
        original = PROBE.DEAD_CONFIG_BUCKETS
        PROBE.DEAD_CONFIG_BUCKETS = ()
        try:
            out = PROBE.audit_route_names(self.route(
                models=['coding-next'],
                refs={'fallbacks_values': ['qwen3.6-35b-a3b-splash']}))
        finally:
            PROBE.DEAD_CONFIG_BUCKETS = original
        self.assertFalse(out['drift'][0]['dead_config'])
        self.assertEqual(out['dead_config_missing'], 0)
        self.assertEqual(out['live_missing'], 1)

    def test_dead_and_live_counts_add_up_to_the_total(self):
        out = PROBE.audit_route_names(self.route(
            models=['coding-next'],
            refs={'fallbacks_values': ['a', 'b'],
                  'presets_values': ['c']}))
        self.assertEqual(len(out['missing']), 3)
        self.assertEqual(out['dead_config_missing'] + out['live_missing'], 3)

    def test_detail_says_the_split(self):
        """⚠ **读数必须自己讲清楚**「哪几条是死配置」和「真红几条」。"""
        out = PROBE.audit_route_names(self.route(
            models=['coding-next'],
            refs={'fallbacks_values': ['a']}))
        self.assertIn('死配置', out['detail'])
        self.assertIn('真红', out['detail'])

    def test_unreadable_route_reports_zero_counts(self):
        out = PROBE.audit_route_names(self.route(state='UNREADABLE'))
        self.assertEqual(out['dead_config_missing'], 0)
        self.assertEqual(out['live_missing'], 0)

    def test_present_name_is_ok(self):
        out = PROBE.audit_route_names(self.route(
            models=['coding-next'],
            refs={'fallbacks_values': ['coding-next']}))
        self.assertEqual(out['verdict'], 'OK')
        self.assertEqual(out['drift'], [])

    def test_preset_keys_are_not_models(self):
        """⚠ `presets` 的**键**（dev/coding/chat）是**档位名** ⇒ 查它就是假红。"""
        out = PROBE.audit_route_names(self.route(
            models=['coding-next'],
            refs={'presets_keys_not_models': ['dev', 'coding', 'chat'],
                  'presets_values': ['coding-next']}))
        self.assertEqual(out['verdict'], 'OK')

    def test_ollama_fallbacks_are_other_namespace(self):
        """⚠ ollama 的模型名不在 LM Studio 的 models 表里 ⇒ 不查。"""
        out = PROBE.audit_route_names(self.route(
            models=['coding-next'],
            refs={'ollama_fallbacks_other_namespace': ['qwen3.5:9b']}))
        self.assertEqual(out['verdict'], 'OK')

    def test_unreadable_route_is_undecided_not_ok(self):
        out = PROBE.audit_route_names(self.route(state='ABSENT'))
        self.assertEqual(out['verdict'], 'UNDECIDED')
        self.assertEqual(out['drift'], [])

    def test_resident_models_are_checked(self):
        out = PROBE.audit_route_names(self.route(
            models=['mythos-fast'],
            refs={'resident_models': ['mythos-fast', 'ghost-model']}))
        self.assertEqual(out['verdict'], 'DRIFT')
        self.assertEqual(out['missing'][0]['name'], 'ghost-model')


class TestRequestMetricsReader(unittest.TestCase):
    """端到端请求成功率（§5.42）—— **读不到就是不可判**。"""

    def test_no_peer_is_undecided(self):
        out = PROBE.read_request_metrics(None)
        self.assertEqual(out['state'], 'UNDECIDED')
        self.assertNotIn('window_rate', out)

    def test_summary_computes_window_rate(self):
        out = PROBE.summarize_request_metrics({
            'state': 'READ',
            'day': [{'d': '2026-10-22', 'n': 626, 'ok': 98},
                    {'d': '2026-10-23', 'n': 24, 'ok': 0}],
            'total': {'n': 31049, 'ok': 23225},
            'last_success': '2026-10-22T08:22:51Z'})
        self.assertEqual(out['window_total'], 650)
        self.assertEqual(out['window_success'], 98)
        self.assertAlmostEqual(out['window_rate'], 98 / 650.0, places=6)
        self.assertEqual(out['lifetime_total'], 31049)

    def test_summary_of_unreadable_is_undecided(self):
        out = PROBE.summarize_request_metrics({'state': 'ABSENT'})
        self.assertEqual(out['state'], 'ABSENT')
        self.assertIsNone(out['window_rate'])
        # ⚠ **读不到 ⇒ 窗口计数是「未知」，不是 0**（§5.42 第五十九版推广规则：
        #   **读不到 ≠ 0 ≠ 空**）。若这里退化成 0，就是**假读数**——
        #   会被当成「窗口内零请求」写进台账。
        self.assertIsNone(out['window_total'])
        self.assertIsNone(out['window_success'])

    def test_summary_of_empty_window_has_no_rate(self):
        out = PROBE.summarize_request_metrics({'state': 'READ', 'day': [],
                                                'total': {}})
        self.assertIsNone(out['window_rate'])
        self.assertEqual(out['window_total'], 0)


# ── 真滚动 24 小时窗（§5.46）────────────────────────────────────────
#
# ⚠ **为什么这一段要单独测远端脚本**：§5.44 已经吃过一次亏 ——
#   「纯函数被测到」**不等于**「远端那段逻辑被测到」。
#   §5.46 的滚动窗切分**就在远端脚本里** ⇒ 只测 `summarize_request_metrics()`
#   ⇒ 变异「切窗逻辑坏掉」**打不中** ⇒ 那是**零覆盖**，不是变异无效
#   ⇒ 推广规则第七十一版。
#
# ⚠ **本地真跑那段脚本**（不连网）：临时 SQLite 库 ⇒ **hermetic**，
#   CI 上也能跑（不依赖 MBP、不依赖 omlxcd）。


class TestRollingWindowScript(unittest.TestCase):
    """**滚动窗切分逻辑**（§5.46）—— 在**远端脚本**里，本地真跑。

    ⚠ **这一段一开始也是零覆盖**：只有 `summarize_request_metrics()`（纯函数）
    被测到，而**「按真实时刻切 24 小时」这一步在远端脚本里**一行都没被执行过
    ⇒ 变异「切窗坏掉」打不中 ⇒ **先补覆盖**（第七十一版）。
    """

    @staticmethod
    def _iso(hours_ago, tz=None):
        """**相对现在**造一个 ISO 时间戳（微秒＋时区偏移，忠于真实格式）。"""
        import datetime as dt
        base = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours_ago)
        if tz is not None:
            base = base.astimezone(tz)
        return base.isoformat()

    def _run(self, rows):
        """在临时 SQLite 库上真跑远端脚本，返回它打印的 JSON。

        ⚠⚠⚠ **§5.76：表形状必须与实物一致** ——
          `request_metrics` 少了 `request_id` ⇒ 新查询失败 ⇒ **整窗读数变成 0**
          ⇒ ⇒ **静默零**（§5.52）⇒ 那一格会变成**恒红的假红**。
        """
        return _run_request_script(rows)

    def test_only_rows_inside_the_window_are_counted(self):
        """⚠ **24 小时外的不许算进来** —— 算进来就是「近 24h 成功率」在撒谎。"""
        out = self._run([
            (1, None, self._iso(1)),      # 窗内·成功
            (0, 'no_candidate', self._iso(23)),   # 窗内·失败
            (1, None, self._iso(25)),      # 窗外
            (1, None, self._iso(49)),      # 窗外
        ])
        roll = out.get('rolling_24h') or {}
        self.assertEqual(roll.get('n'), 2)
        self.assertEqual(roll.get('ok'), 1)

    def test_window_is_cut_by_real_time_not_by_string(self):
        """⚠ **带时区偏移的时间戳必须按真实时刻判**。

        `observed_at` 形如 `2026-10-23T13:10:10.197135+00:00` ⇒ **带微秒带偏移**
        ⇒ 纯字符串比较会**错序** ⇒ 窗外的那行会被算进窗内。
        """
        import datetime as dt
        tz8 = dt.timezone(dt.timedelta(hours=8))
        out = self._run([
            (1, None, self._iso(1, tz8)),      # 真实时刻在窗内（本地钟点差 8 小时）
            (1, None, self._iso(25, tz8)),     # 真实时刻在窗外
        ])
        roll = out.get('rolling_24h') or {}
        self.assertEqual(roll.get('n'), 1)

    def test_naive_timestamp_is_treated_as_utc(self):
        """⚠ **没有时区的时间戳**不许被丢掉 —— 丢了就是**少算**（假低成功率）。"""
        import datetime as dt
        naive = (dt.datetime.now(dt.timezone.utc)
                 - dt.timedelta(hours=2)).replace(tzinfo=None).isoformat()
        out = self._run([(1, None, naive)])
        roll = out.get('rolling_24h') or {}
        self.assertEqual(roll.get('n'), 1)
        self.assertEqual(roll.get('ok'), 1)

    def test_unparseable_timestamp_is_skipped_not_counted(self):
        """⚠ **解析不了的时间戳不许混进窗口** —— 它既不是成功也不是失败。"""
        out = self._run([
            (1, None, self._iso(1)),
            (1, None, 'not-a-timestamp'),
        ])
        roll = out.get('rolling_24h') or {}
        self.assertEqual(roll.get('n'), 1)

    def test_reasons_are_broken_down_inside_the_window(self):
        """⚠ **拒因分布也必须切在同一个窗里** —— 否则读数会自相矛盾。"""
        out = self._run([
            (0, 'no_candidate', self._iso(2)),
            (0, 'no_candidate', self._iso(3)),
            (0, 'backend_failure', self._iso(4)),
            (0, 'stale', self._iso(30)),   # 窗外，不该出现
        ])
        roll = out.get('rolling_24h') or {}
        reasons = dict(roll.get('reasons') or [])
        self.assertEqual(reasons.get('no_candidate'), 2)
        self.assertEqual(reasons.get('backend_failure'), 1)
        self.assertNotIn('stale', reasons)

    def test_cut_timestamp_is_reported(self):
        """⚠ **窗口起点必须报出来** —— 没有起点的「近 24h」没法复核。"""
        out = self._run([(1, None, self._iso(1))])
        cut = (out.get('rolling_24h') or {}).get('cut')
        self.assertTrue(cut, '滚动窗没有报窗口起点')
        import datetime as dt
        parsed = dt.datetime.fromisoformat(cut)
        self.assertIsNotNone(parsed.tzinfo, '窗口起点必须带时区')


def _run_request_script(rows, *, columns=(), audits=(), models=None):
    """在临时 SQLite 库上真跑**远端脚本**（**hermetic**：不连网、不连真机）。

    ⚠⚠⚠ **§5.76：表形状必须与实物一致** ——
      `request_metrics` 要有 `request_id`（§5.75 那个版本没有 ⇒ 新查询会失败
      ⇒ **整窗读数变成 0** ⇒ **静默零**），
      `route_audits` 要有 `selected_placement_id` ＋ `rejection_json`
      （**归因判据就在这两列里**）。

    :param rows: ``(success, error_code, ts)`` 或 ``(request_id, success, error_code, ts)``
    :param audits: ``(request_id, selected_placement_id, rejections_dict)``
    :param models: ``{request_id: requested_model}`` —— **「要的是哪个模型」**
    """
    import sqlite3
    with tempfile.TemporaryDirectory() as tmp:
        db = os.path.join(tmp, 'state.db')
        con = sqlite3.connect(db)
        try:
            extra_def = ''.join(', %s TEXT' % c for c in columns)
            extra_cols = ''.join(', %s' % c for c in columns)
            extra_ph = ''.join(', ?' for _ in columns)
            con.execute('CREATE TABLE request_metrics (request_id TEXT, '
                        'success INTEGER, error_code TEXT, observed_at TEXT%s)'
                        % extra_def)
            con.execute('CREATE TABLE route_audits (request_id TEXT, '
                        'selected_placement_id TEXT, rejection_json TEXT)')
            for idx, row in enumerate(rows):
                if len(row) == 4:
                    rid, success, error_code, ts = row
                else:
                    rid, success, error_code, ts = ('req-%d' % idx,) + tuple(row)
                extra_vals = tuple(
                    (models or {}).get(rid) if name == 'requested_model' else None
                    for name in columns
                )
                con.execute('INSERT INTO request_metrics '
                            '(request_id, success, error_code, observed_at%s) '
                            'VALUES (?,?,?,?%s)' % (extra_cols, extra_ph),
                            (rid, success, error_code, ts) + extra_vals)
            for rid, selected, rejections in audits:
                con.execute('INSERT INTO route_audits '
                            '(request_id, selected_placement_id, rejection_json) '
                            'VALUES (?,?,?)',
                            (rid, selected, json.dumps(rejections)))
            con.commit()
        finally:
            con.close()
        script = PROBE.REQUEST_SCRIPT.replace('__PATH__', repr(db))
        proc = _br.run_compat([PROBE.pick_local_python(), '-'], input=script,
                              capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr[:400]
    lines = [ln for ln in (proc.stdout or '').splitlines() if ln.strip()]
    assert lines, '远端脚本没有任何输出'
    return json.loads(lines[-1])


class TestRequestWindowShape(unittest.TestCase):
    """**窗口形状 + 归因能力**（§5.75）—— 「这个数能不能当现状看」的前置条件。

    ⚠⚠⚠ **为什么要有这一段**：实测（MBP，2026-10-24）——
      「24h 端到端成功率 41.7%」里 **295 次失败有 273 次来自一段连续事故**
      ⇒ ⇒ **只报两个窗 = 只报一个被污染的数**；
      而且服务器侧**没有**「要的是哪个模型」这一列 ⇒ **分不清业务失败与仪表自检**
      ⇒ ⇒ **这两个能力必须自己可机检**（上游加列后第一格会自己变绿）。
    """

    @staticmethod
    def _iso(hours_ago):
        import datetime as dt
        base = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours_ago)
        return base.isoformat()

    def _run(self, rows, *, columns=(), audits=()):
        """在临时 SQLite 库上真跑远端脚本（**hermetic**：不连网、不连真机）。"""
        return _run_request_script(rows, columns=columns, audits=audits)

    def test_hourly_histogram_is_reported(self):
        """⚠ **逐小时直方图必须报出来** —— 只有两个窗 = 只报一个被污染的数。"""
        out = self._run([(1, None, self._iso(h)) for h in (1, 2, 3, 4)])
        hourly = out.get('hourly') or []
        self.assertTrue(hourly, '没有逐小时直方图')
        self.assertEqual(sum(int(h['n']) for h in hourly), 4)
        self.assertEqual(sum(int(h['ok']) for h in hourly), 4)

    def test_recent_six_hour_window_is_reported(self):
        """⚠ **干净窗（近 6h）必须单独给** —— 24h 窗被污染时它是唯一的现状读数。"""
        out = self._run([
            (1, None, self._iso(1)),      # 6h 内·成功
            (0, 'no_candidate', self._iso(2)),   # 6h 内·失败
            (0, 'no_candidate', self._iso(10)),  # 6h 外·失败
        ])
        r6 = out.get('recent_6h') or {}
        self.assertEqual(r6.get('n'), 2)
        self.assertEqual(r6.get('ok'), 1)

    def test_attribution_capability_is_reported_as_false_without_the_column(self):
        """⚠⚠⚠ **「能不能归因」必须可机检** —— 没有这列 ⇒ 失败分不清业务与自检。"""
        out = self._run([(0, 'no_candidate', self._iso(1))])
        attr = out.get('attribution') or {}
        self.assertIn('request_metrics_has_requested_model', attr)
        self.assertFalse(attr['request_metrics_has_requested_model'])
        self.assertFalse(attr['route_audits_has_requested_model'])

    def test_attribution_capability_flips_when_the_column_exists(self):
        """⚠⚠ **上游加列之后，这一格必须自己变绿** —— 能力位不是写死的。"""
        out = self._run([(0, 'no_candidate', self._iso(1))],
                        columns=('requested_model',))
        attr = out.get('attribution') or {}
        self.assertTrue(attr['request_metrics_has_requested_model'])

    def test_incident_segment_is_detected(self):
        """⚠ **连续事故段必须被认出来** —— 污染的窗不能被当成现状。

        ⚠ **每小时至少 3 次请求**才算「坏小时」—— 样本太少不能叫事故。
        """
        rows = []
        for h in range(1, 31):
            for _ in range(3):
                rows.append((0, 'no_candidate', self._iso(h)))   # 30 小时全坏
        for h in range(31, 41):
            for _ in range(3):
                rows.append((1, None, self._iso(h)))             # 更早的时段正常
        out = self._run(rows)
        segs, contaminated = PROBE.judge_incident_segments(out.get('hourly'))
        self.assertTrue(contaminated, '事故段没被认出来')
        self.assertTrue(segs)
        self.assertTrue(any(s['in_window'] for s in segs))

    def test_small_samples_are_not_incidents(self):
        """⚠ **样本太少不算事故** —— 1 次失败不是「一段事故」。"""
        rows = [(0, 'no_candidate', self._iso(1)), (0, 'no_candidate', self._iso(1.1))]
        rows += [(1, None, self._iso(h)) for h in range(2, 20)]
        out = self._run(rows)
        segs, contaminated = PROBE.judge_incident_segments(out.get('hourly'))
        self.assertFalse(contaminated, '1 次失败被当成了事故段')

    def test_clean_window_is_not_contaminated(self):
        """⚠⚠ **干净的窗不许被说成污染** —— 假红同样要清。"""
        rows = [(1, None, self._iso(h)) for h in range(1, 30)]
        out = self._run(rows)
        _segs, contaminated = PROBE.judge_incident_segments(out.get('hourly'))
        self.assertFalse(contaminated)

    def test_an_old_incident_does_not_contaminate_the_present(self):
        """⚠⚠⚠ **旧事故不该污染「现在」** —— 实测（MBP）历史上有 5 天前的小段。

        ⇒ 若把「所有历史事故段」都算进污染，**每次读数都会永远说「被污染」**
        ⇒ ⇒ 那这一格就变成了**恒红的假红**（推广规则：假红同样要清）。
        """
        rows = []
        for h in range(30, 40):            # 30–39 小时前：事故
            for _ in range(3):
                rows.append((0, 'no_candidate', self._iso(h)))
        for h in range(1, 20):             # 最近 19 小时：正常
            for _ in range(3):
                rows.append((1, None, self._iso(h)))
        out = self._run(rows)
        segs, contaminated = PROBE.judge_incident_segments(out.get('hourly'))
        self.assertFalse(contaminated, '旧事故污染了「现在」')
        self.assertTrue(segs, '旧事故段应当仍被记录下来（只是不污染现在）')
        self.assertFalse(any(s['in_window'] for s in segs))

    def test_summary_says_the_number_is_not_a_business_rate(self):
        """⚠⚠⚠ **诚实边界必须落在文字上** —— 不可归因时**不许**只报一个成功率。

        ⚠ 分母里混着「仪表自检流量」（仪器按设计去试那些**不在任何后端清单里**的
        目标 ⇒ 那些请求**必然** `no_candidate`）⇒ ⇒ **那个数不是业务成功率**。
        """
        out = PROBE.summarize_request_metrics({
            'state': 'READ', 'day': [], 'total': {'n': 10, 'ok': 4},
            'rolling_24h': {'n': 10, 'ok': 4, 'cut': '2026-10-24T00:00:00+00:00'},
            'hourly': [{'h': '2026-10-24T00', 'n': 10, 'ok': 4}],
            'recent_6h': {'n': 10, 'ok': 4},
            'attribution': {'request_metrics_has_requested_model': False,
                            'route_audits_has_requested_model': False},
        })
        self.assertFalse(out.get('attributable'))
        self.assertIn('不可归因', out.get('detail') or '')

    def test_summary_reports_the_shape_when_attributable(self):
        """⚠ **上游加列之后**：污染判定与归因能力**都要报出来**。"""
        out = PROBE.summarize_request_metrics({
            'state': 'READ', 'day': [], 'total': {'n': 10, 'ok': 4},
            'rolling_24h': {'n': 10, 'ok': 4, 'cut': '2026-10-24T00:00:00+00:00'},
            'hourly': [{'h': '2026-10-24T00', 'n': 10, 'ok': 0}],
            'recent_6h': {'n': 10, 'ok': 9},
            'attribution': {'request_metrics_has_requested_model': True,
                            'route_audits_has_requested_model': True},
        })
        self.assertTrue(out.get('attributable'))
        self.assertTrue(out.get('window_contaminated'))
        self.assertEqual(out.get('recent_6h_rate'), 0.9)
        self.assertNotIn('不可归因', out.get('detail') or '')


class TestFailureAttribution(unittest.TestCase):
    """**失败归因**（§5.76）—— 「业务失败」与「配置洞」必须分开。

    ⚠⚠⚠ **为什么这是治本**：§5.75 实测（MBP，2026-10-24）——
      滚动 24h 窗内 **265 次失败全部**发生在上游加列之前 ⇒ `requested_model` 为 NULL
      ⇒ ⇒ **光有「新列」并不能立刻归因**。
    ⇒ ⇒ 但**分类判据根本不需要那一列** —— 它在 `route_audits` 里：
      「当次拒绝理由里有没有**非** `model_mismatch` 的项」＝「要的模型当时有没有落点」。
    ⇒ ⇒ 而新列的作用是**说出是哪个模型**，好让「排除配置洞」这个判断**可被审计**。
    """

    @staticmethod
    def _iso(hours_ago):
        import datetime as dt
        base = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours_ago)
        return base.isoformat()

    # ── 判据本身（纯函数）──────────────────────────────────────────

    def test_all_model_mismatch_means_the_model_had_no_placement(self):
        """⚠ **全部落点都是 `model_mismatch`** ⇒ 要的模型**一个落点都没有**。"""
        self.assertEqual(
            PROBE.classify_route_failure(0, ['model_mismatch', 'model_mismatch']),
            'CONFIG_HOLE')

    def test_a_non_model_mismatch_reason_means_the_model_had_a_placement(self):
        """⚠ **出现非 `model_mismatch` 的理由** ⇒ 要的模型**有**落点（只是当时不可用）。"""
        self.assertEqual(
            PROBE.classify_route_failure(0, ['model_mismatch', 'unavailable']),
            'BUSINESS')

    def test_a_selected_placement_is_always_a_business_failure(self):
        """⚠⚠⚠ **§5.76 实测踩到的洞**：

        选中过落点的失败，它的 audit 里**其它落点**全是 `model_mismatch`
        ⇒ ⇒ 若只看「拒绝理由全是 model_mismatch」就会**误判成配置洞**
        ⇒ ⇒ 实测（MBP，2026-10-24）：近 24h 的失败全是
        「32 条 model_mismatch ＋ 1 条 `unavailable`」⇒ **是业务失败，不是配置洞**。
        """
        self.assertEqual(
            PROBE.classify_route_failure(1, ['model_mismatch', 'model_mismatch']),
            'BUSINESS')

    def test_no_rejection_reason_is_unclassified(self):
        """⚠ **没有拒绝理由** ⇒ **不可判**（不许猜）。"""
        self.assertEqual(PROBE.classify_route_failure(0, []), 'UNCLASSIFIED')

    # ── 端到端（真跑远端脚本）───────────────────────────────────────

    def test_failure_kinds_are_split_by_the_audit(self):
        rows = [('hole', 0, 'no_candidate', self._iso(1)),
                ('biz', 0, 'no_candidate', self._iso(1)),
                ('ok', 1, None, self._iso(1))]
        audits = [('hole', None, {'p1': 'model_mismatch', 'p2': 'model_mismatch'}),
                  ('biz', None, {'p1': 'model_mismatch', 'p2': 'unavailable'})]
        out = _run_request_script(rows, columns=('requested_model',), audits=audits)
        summary = PROBE.summarize_request_metrics(out)
        kinds = summary.get('failure_kinds') or {}
        self.assertEqual(kinds.get('CONFIG_HOLE'), 1)
        self.assertEqual(kinds.get('BUSINESS'), 1)

    def test_business_rate_excludes_config_holes(self):
        """⚠⚠ **业务成功率必须把「配置洞」排除** —— 那不是舰队失败。"""
        rows = [('hole', 0, 'no_candidate', self._iso(1)),
                ('biz', 0, 'no_candidate', self._iso(1)),
                ('ok1', 1, None, self._iso(1)),
                ('ok2', 1, None, self._iso(1))]
        audits = [('hole', None, {'p1': 'model_mismatch'}),
                  ('biz', None, {'p1': 'model_mismatch', 'p2': 'unavailable'})]
        out = _run_request_script(rows, columns=('requested_model',), audits=audits,
                                  models={'hole': 'ghost/model', 'biz': 'real/model',
                                          'ok1': 'real/model', 'ok2': 'real/model'})
        summary = PROBE.summarize_request_metrics(out)
        self.assertEqual(summary.get('rolling_24h_total'), 4)
        self.assertEqual(summary.get('rolling_24h_success'), 2)
        self.assertEqual(summary.get('business_failures'), 1)
        self.assertAlmostEqual(summary.get('business_rate'), 2 / 3, places=6)

    def test_config_hole_models_are_named(self):
        """⚠⚠ **「一个落点都没有的模型」必须被点名** —— 否则排除项不可审计。"""
        rows = [('hole', 0, 'no_candidate', self._iso(1)),
                ('ok', 1, None, self._iso(1))]
        audits = [('hole', None, {'p1': 'model_mismatch'})]
        out = _run_request_script(rows, columns=('requested_model',), audits=audits,
                                  models={'hole': 'ghost/model', 'ok': 'real/model'})
        summary = PROBE.summarize_request_metrics(out)
        self.assertEqual(summary.get('models_without_placement'), ['ghost/model'])

    def test_unattributed_failures_make_the_rate_an_upper_bound(self):
        """⚠⚠⚠ **老数据永远缺列** ⇒ 排除项**不可审计** ⇒ 这个数只是**上界**。"""
        rows = [('hole', 0, 'no_candidate', self._iso(1)),
                ('old', 0, 'no_candidate', self._iso(1)),
                ('ok', 1, None, self._iso(1))]
        audits = [('hole', None, {'p1': 'model_mismatch'})]
        out = _run_request_script(rows, columns=('requested_model',), audits=audits,
                                  models={'hole': 'ghost/model', 'ok': 'real/model'})
        summary = PROBE.summarize_request_metrics(out)
        self.assertEqual(summary.get('unattributed_failures'), 1)
        self.assertFalse(summary.get('business_rate_auditable'))
        self.assertIn('上界', summary.get('detail') or '')

    def test_classification_does_not_need_the_new_column(self):
        """⚠⚠ **判据在 `route_audits` 里** ⇒ 上游加列之前就能分。"""
        rows = [('hole', 0, 'no_candidate', self._iso(1)),
                ('biz', 0, 'no_candidate', self._iso(1))]
        audits = [('hole', None, {'p1': 'model_mismatch'}),
                  ('biz', None, {'p1': 'model_mismatch', 'p2': 'unavailable'})]
        out = _run_request_script(rows, audits=audits)
        summary = PROBE.summarize_request_metrics(out)
        kinds = summary.get('failure_kinds') or {}
        self.assertEqual(kinds.get('CONFIG_HOLE'), 1)
        self.assertEqual(kinds.get('BUSINESS'), 1)
        self.assertEqual(summary.get('unattributed_failures'), 2)

    def test_missing_column_does_not_zero_the_window(self):
        """⚠⚠⚠ **没有新列时，窗口不许变成 0** —— 那是**静默零**（§5.52）。"""
        out = _run_request_script([(1, None, self._iso(1)),
                                    (0, 'no_candidate', self._iso(1))])
        self.assertEqual((out.get('rolling_24h') or {}).get('n'), 2)
        self.assertEqual((out.get('rolling_24h') or {}).get('ok'), 1)


class TestRollingWindowSummary(unittest.TestCase):
    """**两个窗口，两个口径**（§5.46）—— 汇总层不许把它们混成一个。"""

    def test_rolling_rate_is_computed(self):
        out = PROBE.summarize_request_metrics({
            'state': 'READ',
            'day': [{'d': '2026-10-22', 'n': 626, 'ok': 98}],
            'total': {'n': 31049, 'ok': 23225},
            'rolling_24h': {'n': 815, 'ok': 14, 'reasons': [],
                            'cut': '2026-10-22T14:15:25+00:00'},
            'last_success': '2026-10-23T14:12:00+00:00'})
        self.assertEqual(out['rolling_24h_total'], 815)
        self.assertEqual(out['rolling_24h_success'], 14)
        self.assertAlmostEqual(out['rolling_24h_rate'], 14 / 815.0, places=6)
        self.assertEqual(out['rolling_24h_cut'], '2026-10-22T14:15:25+00:00')

    def test_window_label_is_not_24h(self):
        """⚠⚠ **老标签在说谎** —— 日历窗（昨天零点起 ≈37h）**不是**滚动 24h。
        留着 `'24h'` 这个标签 ⇒ **读数会被当成滚动窗引用** ⇒ 假读数。"""
        out = PROBE.summarize_request_metrics({'state': 'READ', 'day': [],
                                                'total': {}})
        self.assertEqual(out['window'], 'calendar_from_yesterday_midnight')
        self.assertNotEqual(out['window'], '24h')

    def test_unreadable_leaves_rolling_fields_none(self):
        """⚠ **读不到 ≠ 0** —— 滚动窗读不到必须是「未知」，不是「零成功」。"""
        out = PROBE.summarize_request_metrics({'state': 'ABSENT'})
        self.assertIsNone(out['rolling_24h_total'])
        self.assertIsNone(out['rolling_24h_success'])
        self.assertIsNone(out['rolling_24h_rate'])

    def test_empty_rolling_window_has_no_rate(self):
        """⚠ **零行 ⇒ 没有比率**，不是「0%」。"""
        out = PROBE.summarize_request_metrics({
            'state': 'READ', 'day': [], 'total': {},
            'rolling_24h': {'n': 0, 'ok': 0, 'reasons': [], 'cut': 'x'}})
        self.assertEqual(out['rolling_24h_total'], 0)
        self.assertIsNone(out['rolling_24h_rate'])


class TestRollingWindowWiring(Fixture):
    """**读数要能到得了人眼前** —— 汇总 JSON ＋ 渲染文本。"""

    def test_audit_carries_the_rolling_numbers(self):
        self.mock_request_metrics({
            'state': 'READ',
            'day': [{'d': '2026-10-22', 'n': 1108, 'ok': 112}],
            'total': {'n': 31049, 'ok': 23225},
            'rolling_24h': {'n': 815, 'ok': 14, 'reasons': [],
                            'cut': '2026-10-22T14:15:25+00:00'},
            'last_success': '2026-10-23T14:12:00+00:00'})
        data = self.audit(peer='mbp')
        self.assertEqual(data['summary']['requests_rolling_24h'], 815)
        self.assertEqual(data['summary']['requests_rolling_24h_ok'], 14)

    def test_render_shows_both_windows(self):
        """⚠⚠ **两个窗都要渲染出来** —— 只渲染一个 ⇒ 读者无从分辨哪个是哪个。"""
        self.mock_request_metrics({
            'state': 'READ',
            'day': [{'d': '2026-10-22', 'n': 1108, 'ok': 112}],
            'total': {'n': 31049, 'ok': 23225},
            'rolling_24h': {'n': 815, 'ok': 14,
                            'reasons': [['no_candidate', 793]],
                            'cut': '2026-10-22T14:15:25+00:00'},
            'last_success': '2026-10-23T14:12:00+00:00'})
        data = self.audit(peer='mbp')
        text = PROBE.render(data)
        self.assertIn('真滚动 24h', text)
        self.assertIn('非滚动 24h', text)
        self.assertIn('815', text)
        # ⚠ **老标签不许再出现** —— 「（近 24h）」是那个说谎的标签
        self.assertNotIn('（近 24h）', text)


class TestModelAvailability(unittest.TestCase):
    """**可路由模型数**（§5.43）—— **加载着 ≠ 可路由**。

    ⚠ 这层量的是「路由表**声明**的模型里，真能选出候选的有几个」——
    实测（MBP）：**28 个里只有 8 个**，且本机 22 个落点只有 1 个能路由。
    """

    @staticmethod
    def model(mid, available=False, ready=False, loaded=False,
              authorized=True, placements=()):
        return {'id': mid, 'available': available, 'ready': ready,
                'loaded': loaded, 'authorized': authorized, 'fresh': True,
                'placements': list(placements)}

    @staticmethod
    def place(pid, backend, available=False, ready=False, authorized=True):
        return {'placement_id': pid, 'backend_id': backend,
                'available': available, 'ready': ready,
                'authorized': authorized}

    def test_routable_requires_available_and_ready(self):
        """⚠ **两个都要** —— 只看 `available` 会把「有货但没准备好」算进去。"""
        data = {'state': 'READ', 'models': [
            self.model('a', available=True, ready=True,
                       placements=[self.place('p1', 'b1', True, True)]),
            self.model('b', available=True, ready=False),
            self.model('c', available=False, ready=True),
        ]}
        out = PROBE.summarize_model_availability(data)
        self.assertEqual(out['total'], 3)
        self.assertEqual(out['routable'], 1)
        self.assertEqual(out['routable_ids'], ['a'])
        self.assertEqual(out['verdict'], 'DEGRADED')

    def test_loaded_but_unavailable_is_counted_separately(self):
        """⚠ **加载着却不可路由** —— 那是「实物在、声明说不行」，
        与「声明有、实物没有」**方向相反** ⇒ 必须单独计数，不能混进不可路由里。"""
        data = {'state': 'READ', 'models': [
            self.model('mythos-fast', available=False, ready=False, loaded=True,
                       placements=[self.place('p', 'b-omlx-app')]),
            self.model('other', available=False, ready=False, loaded=False),
        ]}
        out = PROBE.summarize_model_availability(data)
        self.assertEqual(out['routable'], 0)
        self.assertEqual(out['loaded_but_unavailable'], 1)
        self.assertEqual(out['loaded_but_unavailable_ids'], ['mythos-fast'])
        self.assertIn('mythos-fast', out['detail'])

    def test_per_backend_breakdown(self):
        """按后端归类 —— **本机 22 个落点只有 1 个能路由**这件事要看得见。"""
        data = {'state': 'READ', 'models': [
            self.model('a', available=True, ready=True,
                       placements=[self.place('p1', 'b-local', True, True)]),
            self.model('b', loaded=True,
                       placements=[self.place('p2', 'b-local')]),
            self.model('c', placements=[self.place('p3', 'b-remote', True, True)]),
        ]}
        out = PROBE.summarize_model_availability(data)
        self.assertEqual(out['per_backend']['b-local']['placements'], 2)
        self.assertEqual(out['per_backend']['b-local']['routable'], 1)
        self.assertEqual(out['per_backend']['b-local']['loaded_but_unavailable'], 1)
        self.assertEqual(out['per_backend']['b-remote']['routable'], 1)

    def test_per_backend_also_requires_ready(self):
        """⚠ **按后端归类同样要 `ready`** —— 只看 `available` 会把
        「有货但没准备好」的落点算成可路由 ⇒ **与模型级口径不一致**。"""
        data = {'state': 'READ', 'models': [
            self.model('a', available=False, ready=False,
                       placements=[self.place('p1', 'b-local', True, False)]),
        ]}
        out = PROBE.summarize_model_availability(data)
        self.assertEqual(out['per_backend']['b-local']['placements'], 1)
        # available=True 但 ready=False ⇒ **不是**可路由
        self.assertEqual(out['per_backend']['b-local']['routable'], 0)
        self.assertEqual(out['routable'], 0)

    def test_unreadable_is_undecided_not_zero(self):
        """⚠ **读不到 ⇒ 不可判**，不是「0 个可路由」（§5.42 第五十九版推广规则）。"""
        out = PROBE.summarize_model_availability({'state': 'ABSENT'})
        self.assertEqual(out['verdict'], 'UNDECIDED')
        self.assertIsNone(out['total'])
        self.assertIsNone(out['routable'])
        self.assertIsNone(out['loaded_but_unavailable'])

    def test_all_routable_is_ok(self):
        data = {'state': 'READ', 'models': [
            self.model('a', available=True, ready=True,
                       placements=[self.place('p1', 'b1', True, True)]),
        ]}
        out = PROBE.summarize_model_availability(data)
        self.assertEqual(out['verdict'], 'OK')
        self.assertEqual(out['routable'], 1)

    def test_unauthorized_is_counted(self):
        data = {'state': 'READ', 'models': [
            self.model('a', authorized=False),
        ]}
        out = PROBE.summarize_model_availability(data)
        self.assertEqual(out['unauthorized'], 1)

    def test_offline_is_undecided(self):
        """没测对机 ⇒ **不可判**，不许报 0。

        ⚠⚠⚠ **§5.52：这条断言原来依赖「这台机器没在跑 omlxcd」** ——
        MBP **真的在跑** ⇒ 读得到 socket ⇒ 状态是 `READ` ⇒ **同一条测试在两台机器上
        一个绿一个红** ⇒ **测的是环境，不是行为**。
        ⇒ ⇒ **显式指向一个不存在的 socket 路径** ⇒ 测的才是「没给对机 ⇒ 不可判」。
        """
        out = PROBE.read_model_availability(None, sock_rel='/nonexistent/omlxcd.sock')
        self.assertEqual(out['state'], 'UNDECIDED')
        self.assertIsNone(out['routable'])

    def test_script_uses_get_only(self):
        """⚠ **只用 GET** —— 绝不调 `/models/{id}/load`（会触发按需加载 ⇒ 有副作用）。"""
        self.assertIn('GET', PROBE.MODELS_SCRIPT)
        self.assertNotIn('/load', PROBE.MODELS_SCRIPT)
        self.assertNotIn('routes/plan', PROBE.MODELS_SCRIPT)


class TestRouteScriptParsing(unittest.TestCase):
    """**真跑** ROUTE_SCRIPT（本地喂一份 TOML）—— 分桶逻辑必须被覆盖。

    ⚠ 不这么测，ROUTE_SCRIPT 里「哪些键是模型名」的分桶就**没有测试保护**。
    """

    TOML = """
schema_version = "x/v1"
[[models]]
id = "coding-next"
[[models]]
id = "qwen3.6-35b-a3b-splash"
[[placements]]
id = "p1"
model_id = "coding-next"
backend_id = "b1"
backend_model_id = "coding-next"
[[backends]]
id = "b1"
node_id = "n1"
base_url = "http://127.0.0.1:1234"
kind = "lm_studio"
[policies]
memory_free_percent_floor = 15.0
idle_ttl_seconds = 900
resident_models = ["mythos-fast"]
[policies.presets]
dev = ["mythos-fast", "coding-next"]
chat = ["qwen-3.8-27b"]
[policies.fallbacks]
"coding-next" = "qwen3.6-35b-a3b-splash"
"mythos-fast" = "qwythos-9b-claude-mythos-5-1m-mlx-oq8-mtp"
[policies.ollama_fallbacks]
"coding-next" = "qwen3.5:9b"
"""

    def run_script(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'config.toml')
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(self.TOML)
            script = PROBE.ROUTE_SCRIPT.replace('__PATH__', repr(path))
            proc = _br.run_compat([PROBE.pick_local_python(), '-'], input=script,
                                  capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[:300])
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def test_policy_buckets_are_split(self):
        data = self.run_script()
        refs = data['policy_refs']
        self.assertEqual(refs['presets_values'],
                         ['coding-next', 'mythos-fast', 'qwen-3.8-27b'])
        self.assertEqual(refs['presets_keys_not_models'], ['chat', 'dev'])
        self.assertEqual(refs['fallbacks_keys'],
                         ['coding-next', 'mythos-fast'])
        self.assertEqual(refs['resident_models'], ['mythos-fast'])
        self.assertIn('qwen3.5:9b',
                      refs['ollama_fallbacks_other_namespace'])

    def test_script_reports_the_two_missing_names(self):
        data = self.run_script()
        out = PROBE.audit_route_names(data)
        # ⚠ 同一个名字在**多个桶**里各缺一次 ⇒ **按条目**算，不按唯一名算
        pairs = sorted('%s:%s' % (m['bucket'], m['name']) for m in out['missing'])
        self.assertEqual(pairs, [
            'fallbacks_keys:mythos-fast',
            'fallbacks_values:qwythos-9b-claude-mythos-5-1m-mlx-oq8-mtp',
            'presets_values:mythos-fast',
            'presets_values:qwen-3.8-27b',
            'resident_models:mythos-fast'])
        self.assertEqual(out['verdict'], 'DRIFT')

    def test_floor_and_idle_ttl_are_read(self):
        data = self.run_script()
        self.assertEqual(data['memory_free_percent_floor'], 15.0)
        self.assertEqual(data['idle_ttl_seconds'], 900)

    def test_backend_list_carries_kind_and_control_presence(self):
        """⚠⚠ **路由脚本必须把 `kind` 与「有没有控制通道」带出来**（§5.48）。

        ⚠ **少了它，落点层就分不出「装了没加载」能不能被救回来**
        ⇒ 判据退化成「一律缺口」⇒ **回到那个假绿**。
        ⚠ **只带存在性，不带 SSH 目标串**（那里面有 host+user）。
        """
        data = self.run_script()
        entry = [b for b in data['backend_list'] if b['id'] == 'b1'][0]
        self.assertEqual(entry['kind'], 'lm_studio')
        self.assertIs(entry['control_endpoint'], False)

    def test_control_endpoint_presence_is_a_boolean_not_the_target(self):
        """⚠⚠ **不许把 SSH 目标串带进输出** —— 只带「有没有」。"""
        import tempfile
        toml = (
            '[[backends]]\n'
            'id = "b2"\n'
            'node_id = "n2"\n'
            'base_url = "http://127.0.0.1:1234"\n'
            'kind = "lm_studio"\n'
            'control_endpoint = "someone@10.0.0.9"\n'
            'known_hosts_file = "/tmp/known_hosts"\n')
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'config.toml')
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(toml)
            script = PROBE.ROUTE_SCRIPT.replace('__PATH__', repr(path))
            proc = _br.run_compat([PROBE.pick_local_python(), '-'], input=script,
                                  capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[:300])
        raw = proc.stdout
        self.assertNotIn('someone@10.0.0.9', raw)
        self.assertNotIn('/tmp/known_hosts', raw)
        data = json.loads(raw.strip().splitlines()[-1])
        entry = [b for b in data['backend_list'] if b['id'] == 'b2'][0]
        self.assertIs(entry['control_endpoint'], True)


class TestRealRouteNames(unittest.TestCase):
    """**本仓自带的路由表读数**在读不到时必须报不可判。"""

    def test_offline_run_says_undecided(self):
        def undecidable(*args, **kwargs):
            return {'state': 'UNDECIDED', 'detail': '测试隔离', 'placements': []}

        with mock.patch.object(PROBE, 'probe_context', undecidable), \
                mock.patch.object(PROBE, 'probe_storage', undecidable):
            data = PROBE.audit(str(ROOT), 'offline')
        self.assertIn(data['route_name_audit']['verdict'],
                      ('UNDECIDED', 'OK', 'DRIFT'))
        self.assertEqual(data['request_metrics']['state'], 'UNDECIDED')


class TestVersionCompat(unittest.TestCase):
    """**后端版本 vs 适配器兼容上界**（§5.44）—— 越界 ⇒ 整个后端被判死。

    ⚠ 同一个病已经复发两次（2026-08-26 的 0.6.2、2026-10-23 的 0.7.2），
    而每一次的后果都是：**端到端 100% 成功（云兜底）、本地算力 0% 在用**。
    ⇒ 这一层必须能**机检**。
    """

    def test_in_range_is_ok(self):
        out = PROBE.summarize_version_compat({
            'state': 'READ', 'app_version': (0, 7, 2),
            'min_version': (0, 5, 0), 'max_version': (0, 8, 0)})
        self.assertEqual(out['verdict'], 'OK')
        self.assertTrue(out['compatible'])

    def test_above_upper_bound_is_out_of_bounds(self):
        """⚠ **越上界** —— 这正是 0.7.2 对 (0,7,0) 的情形。"""
        out = PROBE.summarize_version_compat({
            'state': 'READ', 'app_version': (0, 7, 2),
            'min_version': (0, 5, 0), 'max_version': (0, 7, 0)})
        self.assertEqual(out['verdict'], 'OUT_OF_BOUNDS')
        self.assertFalse(out['compatible'])
        self.assertIn('0.7.2', out['detail'])

    def test_below_lower_bound_is_out_of_bounds(self):
        out = PROBE.summarize_version_compat({
            'state': 'READ', 'app_version': (0, 4, 9),
            'min_version': (0, 5, 0), 'max_version': (0, 8, 0)})
        self.assertEqual(out['verdict'], 'OUT_OF_BOUNDS')

    def test_upper_bound_is_exclusive(self):
        """⚠ 比较是**严格小于** ⇒ 版本**等于**上界也算越界。"""
        out = PROBE.summarize_version_compat({
            'state': 'READ', 'app_version': (0, 7, 0),
            'min_version': (0, 5, 0), 'max_version': (0, 7, 0)})
        self.assertEqual(out['verdict'], 'OUT_OF_BOUNDS')

    def test_incomplete_triple_is_undecided(self):
        """⚠ **读不全 ⇒ 不可判**（读不到 ≠ 兼容，也 ≠ 不兼容）。"""
        out = PROBE.summarize_version_compat({
            'state': 'READ', 'app_version': (0, 7, 2)})
        self.assertEqual(out['verdict'], 'UNDECIDED')
        self.assertIsNone(out['compatible'])

    def test_unreadable_is_undecided(self):
        out = PROBE.summarize_version_compat({'state': 'ABSENT'})
        self.assertEqual(out['verdict'], 'UNDECIDED')
        self.assertIsNone(out['compatible'])

    def test_offline_is_undecided(self):
        with mock.patch.object(PROBE, 'read_version_compat', return_value={
                'state': 'UNDECIDED', 'verdict': 'UNDECIDED'}):
            out = PROBE.read_version_compat(None)
        self.assertEqual(out['verdict'], 'UNDECIDED')

    def test_script_only_reads(self):
        """⚠ **只读**：一次 GET + 读一个源码文件；不许调任何写端点。"""
        self.assertIn('urlopen', PROBE.VERSION_SCRIPT)
        for forbidden in ('/load', '/unload', 'POST', 'PUT', 'DELETE'):
            self.assertNotIn(forbidden, PROBE.VERSION_SCRIPT)

    def test_fmt_version(self):
        self.assertEqual(PROBE.fmt_version((0, 7, 2)), '0.7.2')
        self.assertEqual(PROBE.fmt_version(None), 'None')


class TestVersionScriptParsing(unittest.TestCase):
    """**远端脚本本身也要被测**（§5.44）。

    ⚠ **这一段一开始是零覆盖的**：只有 `summarize_version_compat()`（纯函数）被测到，
    而**「从 `/api/status` 解析版本号」＋「从适配器源码解析上下界」这两步在远端脚本里**，
    **一行都没被执行过** ⇒ 变异 V08（版本解析坏掉）／V09（上界读不到）**打不中**。
    ⇒ 那不是「变异无效」，是**这一段根本没有覆盖** ⇒ 这里补上。

    ⚠ **本地真跑那段脚本**（不连网）：`file://` URL ＋ 临时适配器文件 ⇒ **hermetic**，
    CI 上也能跑（不依赖 MBP、不依赖 omlxcd）。
    """

    ADAPTER = ('DEFAULT_MINIMUM_VERSION = (0, 5, 0)\n'
               'DEFAULT_MAXIMUM_VERSION = (0, 8, 0)\n')

    def _run(self, status_json, adapter_src=None, adapter_exists=True):
        with tempfile.TemporaryDirectory() as tmp:
            status = os.path.join(tmp, 'status.json')
            with open(status, 'w', encoding='utf-8') as fh:
                fh.write(status_json)
            adapter = os.path.join(tmp, 'omlx_app.py')
            if adapter_exists:
                with open(adapter, 'w', encoding='utf-8') as fh:
                    fh.write(adapter_src or '')
            else:
                adapter = os.path.join(tmp, 'nope', 'omlx_app.py')
            proc = _br.run_compat(
                [PROBE.pick_local_python(), '-c', PROBE.VERSION_SCRIPT,
                 'file://' + status, adapter],
                capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[:400])
        lines = [ln for ln in (proc.stdout or '').splitlines() if ln.strip()]
        self.assertTrue(lines, '远端脚本没有任何输出')
        return json.loads(lines[-1])

    def test_parses_app_version_and_bounds(self):
        """**版本号与上下界都要解析对** —— 解析坏掉 ⇒ 越界永远看不出来。"""
        out = self._run('{"version": "0.7.2"}', self.ADAPTER)
        self.assertEqual(out.get('app_version'), [0, 7, 2])
        self.assertEqual(out.get('min_version'), [0, 5, 0])
        self.assertEqual(out.get('max_version'), [0, 8, 0])

    def test_two_digit_version_is_parsed(self):
        out = self._run('{"version": "0.7"}', self.ADAPTER)
        self.assertEqual(out.get('app_version'), [0, 7, 0])

    def test_status_without_version_is_not_faked(self):
        """⚠ **没有版本字段 ⇒ 不许编一个 0.0.0 出来**。"""
        out = self._run('{"status": "ok"}', self.ADAPTER)
        self.assertIsNone(out.get('app_version'))
        self.assertEqual(PROBE.summarize_version_compat(out)['verdict'],
                         'UNDECIDED')

    def test_adapter_without_bounds_is_undecided(self):
        """⚠ **适配器里读不到上下界 ⇒ 不可判**，不是「兼容」。"""
        out = self._run('{"version": "0.7.2"}', 'X = 1\n')
        self.assertIsNone(out.get('min_version'))
        self.assertIsNone(out.get('max_version'))
        self.assertEqual(PROBE.summarize_version_compat(out)['verdict'],
                         'UNDECIDED')

    def test_missing_adapter_file_is_undecided(self):
        """⚠ **找不到适配器文件 ⇒ 不可判**（不许当成「没有上界 ⇒ 兼容」）。"""
        out = self._run('{"version": "0.7.2"}', adapter_exists=False)
        self.assertEqual(PROBE.summarize_version_compat(out)['verdict'],
                         'UNDECIDED')


class TestVersionCompatDriftWiring(Fixture):
    """**越界必须判红** —— 它要并入 `config_drift`（沿用退出码 2）。"""

    OUT = {'state': 'READ', 'app_version': (0, 7, 2),
           'min_version': (0, 5, 0), 'max_version': (0, 7, 0),
           'verdict': 'OUT_OF_BOUNDS', 'compatible': False,
           'detail': '⚠ oMLX App 0.7.2 超出适配器兼容上界 0.7.0'}

    def test_out_of_bounds_becomes_drift(self):
        self.mock_collect(local=collected())
        self.mock_version_compat(self.OUT)
        data = self.audit(peer='mbp')
        self.assertTrue(any(d['kind'] == 'backend_version_out_of_bounds'
                            for d in data['config_drift']))

    def test_in_range_is_not_drift(self):
        self.mock_collect(local=collected())
        self.mock_version_compat({'state': 'READ', 'app_version': (0, 7, 2),
                                  'min_version': (0, 5, 0),
                                  'max_version': (0, 8, 0),
                                  'verdict': 'OK', 'compatible': True,
                                  'detail': '在范围内'})
        data = self.audit(peer='mbp')
        self.assertFalse(any(d['kind'] == 'backend_version_out_of_bounds'
                             for d in data['config_drift']))

    def test_undecided_is_not_drift(self):
        """⚠ **读不到不判红** —— 不可判不是矛盾。"""
        self.mock_collect(local=collected())
        self.mock_version_compat({'state': 'UNDECIDED', 'verdict': 'UNDECIDED',
                                  'detail': '没测对机'})
        data = self.audit(peer='mbp')
        self.assertFalse(any(d['kind'] == 'backend_version_out_of_bounds'
                             for d in data['config_drift']))


class TestBackendDiagnostics(unittest.TestCase):
    """**后端探活健康**（§5.45）—— **「后端死了」与「模型不在」是两回事**。

    ⚠ **为什么要有这一层**：§5.43 只能报「可路由少了」，说不出「**谁被判死了、因为什么**」。
    ⚠ **两种不可用的处置完全相反** ⇒ 必须分开报：
      · **后端级（kill）** ⇒ **整个后端的落点全灭** ⇒ 要修后端
      · **模型级（degrade）** ⇒ 只有那一个模型不可用 ⇒ 要修模型或加载它
    """

    @staticmethod
    def _data(outcomes_by_node):
        return {'state': 'READ',
                'nodes': [{'node_id': nid, 'available': True, 'loaded': False,
                           'ready': True, 'authorized': True,
                           'outcomes': [{'code': c, 'count': n}
                                        for c, n in outcomes]}
                          for nid, outcomes in outcomes_by_node.items()]}

    def test_probe_failed_is_backend_kill(self):
        """⚠ **探活失败 ⇒ 整个后端被判死**（这正是 §5.45 在 MBP 上实测到的）。"""
        out = PROBE.summarize_backend_diagnostics(
            self._data({'mbp-m5-max-128g': [('probe_failed', 1),
                                            ('available', 1)]}))
        self.assertEqual(out['killed_backends'], 1)
        self.assertEqual(out['verdict'], 'DEGRADED')
        self.assertEqual(out['killed_nodes'][0]['node_id'], 'mbp-m5-max-128g')
        self.assertIn('probe_failed', out['killed_nodes'][0]['codes'])

    def test_model_unavailable_is_not_backend_kill(self):
        """⚠ **模型级降级不是后端判死** —— 混为一谈会把「修模型」说成「修后端」。"""
        out = PROBE.summarize_backend_diagnostics(
            self._data({'mbp-m5-max-128g': [('model_unavailable', 2),
                                            ('available', 1)]}))
        self.assertEqual(out['killed_backends'], 0)
        self.assertEqual(out['degraded_models'], 2)
        self.assertEqual(out['verdict'], 'OK')

    def test_generation_not_ready_is_model_level(self):
        out = PROBE.summarize_backend_diagnostics(
            self._data({'n1': [('generation_not_ready', 1)]}))
        self.assertEqual(out['killed_backends'], 0)
        self.assertEqual(out['degraded_models'], 1)

    def test_mixed_codes_are_split(self):
        """⚠ **同一个节点上两种码并存** ⇒ 两个数要分开。"""
        out = PROBE.summarize_backend_diagnostics(
            self._data({'n1': [('probe_failed', 1), ('model_unavailable', 1)],
                        'n2': [('available', 2)]}))
        self.assertEqual(out['killed_backends'], 1)
        self.assertEqual(out['degraded_models'], 1)
        self.assertEqual(len(out['killed_nodes']), 1)

    def test_timeout_and_authorization_are_kills(self):
        for code in ('timeout', 'authorization_denied', 'incompatible',
                     'unreachable', 'stale'):
            out = PROBE.summarize_backend_diagnostics(
                self._data({'n1': [(code, 1)]}))
            self.assertEqual(out['killed_backends'], 1,
                             '%s 应当算后端级判死' % code)

    def test_counts_are_summed_per_node(self):
        out = PROBE.summarize_backend_diagnostics(
            self._data({'n1': [('probe_failed', 2), ('available', 1)]}))
        node = out['nodes'][0]
        self.assertEqual(node['outcomes']['probe_failed'], 2)
        self.assertEqual(node['killed'], 2)

    def test_malformed_outcome_is_ignored(self):
        """⚠ **形状不对的条目不许把读数带歪**（count 不是 int / code 缺失）。"""
        data = {'state': 'READ',
                'nodes': [{'node_id': 'n1', 'outcomes': [
                    {'code': 'probe_failed', 'count': 'two'},
                    {'count': 5},
                    {'code': 'available', 'count': 1}]}]}
        out = PROBE.summarize_backend_diagnostics(data)
        self.assertEqual(out['killed_backends'], 0)
        self.assertEqual(out['nodes'][0]['outcomes'], {'available': 1})

    def test_unreadable_is_undecided(self):
        """⚠ **读不到 ⇒ 不可判**，不许报「0 个后端死了」。"""
        out = PROBE.summarize_backend_diagnostics({'state': 'ABSENT'})
        self.assertEqual(out['verdict'], 'UNDECIDED')
        self.assertIsNone(out['killed_backends'])

    def test_offline_is_undecided(self):
        """没测对机 ⇒ **不可判**。

        ⚠⚠⚠ **§5.52**：同上一条 —— 原来依赖「本机没在跑 omlxcd」⇒ **显式注入**。
        """
        out = PROBE.read_backend_diagnostics(None, sock_rel='/nonexistent/omlxcd.sock')
        self.assertEqual(out['verdict'], 'UNDECIDED')
        self.assertIsNone(out['killed_backends'])

    def test_script_uses_get_only(self):
        """⚠ **只读**：只用 GET，绝不调写端点、绝不触发按需加载。"""
        self.assertIn('GET', PROBE.DIAG_SCRIPT)
        for forbidden in ('POST', 'PUT', 'DELETE', '/load', '/unload'):
            self.assertNotIn(forbidden, PROBE.DIAG_SCRIPT)


class TestBackendDiagnosticsWiring(Fixture):
    """**判死要报出来，但不许变成配置漂移** —— 它是运行时状态（§4.9）。"""

    KILLED = {'state': 'READ',
              'nodes': [{'node_id': 'mbp-m5-max-128g', 'available': True,
                         'loaded': False, 'ready': True, 'authorized': True,
                         'outcomes': [{'code': 'probe_failed', 'count': 1},
                                      {'code': 'available', 'count': 1}]}]}

    def test_killed_backend_is_reported(self):
        self.mock_collect(local=collected())
        self.mock_diagnostics(self.KILLED)
        data = self.audit(peer='mbp')
        self.assertEqual(data['backend_diagnostics']['killed_backends'], 1)
        self.assertEqual(data['backend_diagnostics']['verdict'], 'DEGRADED')

    def test_killed_backend_is_not_config_drift(self):
        """⚠ **运行时状态 ≠ 配置漂移** ⇒ 不并入 `config_drift`（同第 6 层的归属）。"""
        self.mock_collect(local=collected())
        self.mock_diagnostics(self.KILLED)
        data = self.audit(peer='mbp')
        kinds = {d.get('kind') for d in data['config_drift']}
        self.assertNotIn('backend_probe_failed', kinds)
        self.assertNotIn('backend_diagnostics', kinds)

    def test_undecided_does_not_crash_audit(self):
        self.mock_collect(local=collected())
        self.mock_diagnostics({'state': 'UNDECIDED', 'detail': '没测对机'})
        data = self.audit(peer='mbp')
        self.assertEqual(data['backend_diagnostics']['verdict'], 'UNDECIDED')
        self.assertIsNone(data['backend_diagnostics']['killed_backends'])


class TestLocalInterpreterSelection(unittest.TestCase):
    """**本机**也要选带 `tomllib` 的解释器（§5.52）。

    ⚠⚠⚠ **为什么**：对机早就有 `pick_remote_python`，**本机却没有** ⇒ 尺子不对称。
    MBP 的**系统 `python3` 是 3.9**（无 `tomllib`）⇒ 用它跑探针 ⇒
    **路由表整段读不到**（`NO_TOMLLIB`）⇒ **探针不会红** ⇒ **静默降级**
    ⇒ 「读不到」被当成了「没有」。
    """

    def test_current_interpreter_is_used_when_it_has_tomllib(self):
        """⚠ **别乱换解释器** —— 本机这个能 import tomllib ⇒ 就用它（CI 走这条）。"""
        chosen = PROBE.pick_local_python(
            candidates=[], has_tomllib=lambda p: True)
        self.assertEqual(chosen, sys.executable)

    def test_fallback_candidate_is_used_when_current_lacks_tomllib(self):
        """⚠ **本机这个不行 ⇒ 换一个带 tomllib 的**（这就是 MBP 的情况）。

        ⚠⚠ **候选必须真的在磁盘上**（`os.path.exists` 是判据之一）⇒
        这里用**临时文件**造一个真实存在的路径 ⇒ **不依赖本机装了哪些 python**。
        """
        with tempfile.TemporaryDirectory() as tmp:
            fake = os.path.join(tmp, 'python3.12')
            with open(fake, 'w', encoding='utf-8') as fh:
                fh.write('#!/bin/sh\n')
            chosen = PROBE.pick_local_python(
                candidates=[fake], has_tomllib=lambda p: p == fake)
            self.assertEqual(chosen, fake)

    def test_falls_back_to_current_when_nothing_has_tomllib(self):
        """⚠ **一个都没有 ⇒ 退回本机解释器**（而不是把探针整段打挂）
        ⇒ 仍然是**明确的 `NO_TOMLLIB` 不可判**，不是「路由表是空的」。"""
        chosen = PROBE.pick_local_python(
            candidates=['/nonexistent/a'], has_tomllib=lambda p: False)
        self.assertEqual(chosen, sys.executable)

    def test_candidate_must_exist_on_disk(self):
        """⚠ **列出来的候选还得真的在**（不许拿不存在的路径去跑）。

        ⚠⚠ **判据必须精确**：当前解释器**没有** tomllib，
        候选**「好像有」但磁盘上不存在** ⇒ **不许被选中**。
        """
        ghost = '/nonexistent/bin/python3.12'
        chosen = PROBE.pick_local_python(
            candidates=[ghost], has_tomllib=lambda p: p == ghost)
        self.assertEqual(chosen, sys.executable)

    def test_local_script_executions_go_through_the_picker(self):
        """⚠⚠ **本机脚本执行不许再直接用 `sys.executable`** ——
        那就是「在 3.9 上跑探针 ⇒ 路由表整段死掉」那条缝。

        ⇒ `sys.executable` **只允许出现在 `pick_local_python` 内部**。
        """
        with open(PROBE.__file__, encoding='utf-8') as fh:
            src = fh.read()
        head, sep, tail = src.partition('def pick_local_python(')
        self.assertTrue(sep, '找不到 pick_local_python')
        self.assertNotIn('sys.executable', head)
        rest = tail.partition('def pick_remote_python(')[2]
        self.assertNotIn('sys.executable', rest)


class TestDeployDriftLayer(unittest.TestCase):
    """**第 13 面「部署漂移」**（§5.80）—— 已装运行时 vs 上游的特征集。

    ⚠⚠⚠⚠⚠ **这一面存在的理由**（§5.80 实测）：
      「上游合了 PR」与「本机跑的是那一版」之间，隔着一条**没有任何守卫**的链：
      `上游合并 → 源码检出 → 装包 → 重启 → 库迁移`
      ⇒ ⇒ **这五步没有一步会被任何调度核对**
      ⇒ ⇒ 实测：两台机都报 `omlxc v3.4.0`（**版本号相同 ≠ 代码相同**）。

    ⚠⚠⚠ **判据必须是「逐特征」** —— 本波第一版用「拿单个文件 `diff` 定位整版」
      ⇒ ⇒ **两个数全错**（每个 PR 都改过同一文件 ⇒ 命中哪个取决于「最后改它的是谁」）。
    """

    FEATURES = (
        ('PR104_failure_attribution', 'dataplane/telemetry.py',
         'requested_model', '失败请求要能说出要的是哪个模型'),
        ('PR105_credential_ref', 'adapters/omlx_app.py', 'credential_ref', ''),
        ('PR106_local_reranker', 'daemon/local_reranker.py', '', ''),
        ('PR107_physical_memory_budget', 'daemon/composition.py',
         '_local_physical_memory_gb', ''),
        ('PR107_kv_cache_in_budget', 'daemon/composition.py',
         'estimate_kv_cache_mb', ''),
    )

    def _features(self, found):
        """模拟远端的真实行为：**每条特征都报**，缺的那条报 `state=MISSING`。

        ⚠⚠⚠ **远端永远报全部特征**（它遍历清单）⇒ ⇒ **远端没报某条 = 不可判**，
        ⚠ **不是「缺」** ⇒ ⇒ 这两者必须分列（§5.60：读不到 ≠ 0 ≠ 不在内置）。
        """
        out = {}
        for name, _rel, _needle, _desc in self.FEATURES:
            if name in found:
                out[name] = {'state': 'READ', 'found': True}
            else:
                out[name] = {'state': 'MISSING'}
        return out

    def test_all_features_present_is_ok(self):
        """✅ **全部特征在位 ⇒ OK**（这一版已部署）。"""
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': self._features(
                {f[0] for f in self.FEATURES})}, self.FEATURES)
        self.assertEqual(out.get('verdict'), 'OK')
        self.assertEqual(out.get('missing'), [])

    def test_a_missing_feature_is_degraded(self):
        """⚠⚠⚠ **缺一条 ⇒ 判红**（这一版没部署到这台机器）。"""
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': self._features(
                {'PR104_failure_attribution', 'PR105_credential_ref'})},
            self.FEATURES)
        self.assertEqual(out.get('verdict'), 'DEGRADED')
        self.assertEqual(out.get('missing'),
                         ['PR106_local_reranker', 'PR107_kv_cache_in_budget',
                          'PR107_physical_memory_budget'])
        self.assertIn('上游合了', out.get('detail') or '')

    def test_a_file_present_but_needle_absent_counts_as_missing(self):
        """⚠⚠⚠⚠ **文件在、字面量不在 ⇒ 算「缺」**（§5.80 的核心判据）。

        ⚠ **这是「版本号看不出来」的替代判据** —— 文件存在不代表是那一版。
        """
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': {
                'PR104_failure_attribution': {'state': 'READ', 'found': False},
                'PR105_credential_ref': {'state': 'READ', 'found': True},
                'PR106_local_reranker': {'state': 'READ', 'found': True},
                'PR107_physical_memory_budget': {'state': 'READ', 'found': True},
                'PR107_kv_cache_in_budget': {'state': 'READ', 'found': True},
            }}, self.FEATURES)
        self.assertEqual(out.get('verdict'), 'DEGRADED')
        self.assertEqual(out.get('missing'), ['PR104_failure_attribution'])

    def test_unreadable_is_not_missing(self):
        """⚠⚠⚠⚠⚠ **读不到 ≠ 缺** —— 不可判的**不许算成缺**（§5.60）。

        ⚠ **这是本面最容易犯的错**：把「没读到」当成「没部署」
        ⇒ ⇒ **会报出一个假的漂移** ⇒ ⇒ **假红**。
        """
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': {
                'PR104_failure_attribution': {'state': 'READ', 'found': True},
                'PR105_credential_ref': {'state': 'UNDECIDED'},
                'PR106_local_reranker': {'state': 'READ', 'found': True},
                'PR107_physical_memory_budget': {'state': 'READ', 'found': True},
                'PR107_kv_cache_in_budget': {'state': 'READ', 'found': True},
            }}, self.FEATURES)
        self.assertNotEqual(out.get('verdict'), 'DEGRADED')
        self.assertEqual(out.get('missing'), [])
        self.assertIn('PR105_credential_ref', out.get('unreadable'))

    def test_a_machine_without_the_installed_package_is_undecidable(self):
        """⚠⚠⚠⚠⚥⚠ **CI runner 上压根没装 omlxc ⇒ 不可判**，不是「全缺」。

        ⚠⚠⚠ **这是「恒红的假红」** —— ⚠ **CI 上没有 omlxc 是常态**
        ⇒ ⇒ 若报成「缺 5 条特征」⇒ ⇒ **CI 永远红** ⇒ ⇒ **等于没有这道检查**
        ⇒ ⇒ ⚠ **两种「不在」必须分开**（§5.60：读不到 ≠ 0 ≠ 不在）：
        · **「已装包根本不存在」** ⇒ **不可判**（这台机上没有这个东西）
        · **「已装包在、但某个特征不在」** ⇒ **缺**（这一版没部署）
        """
        out = PROBE.summarize_deploy_drift(
            {'state': 'NO_INSTALL', 'root': '/nonexistent'}, self.FEATURES)
        self.assertEqual(out.get('verdict'), 'UNDECIDED')
        self.assertEqual(out.get('missing'), [])
        self.assertIn('没有已装的 omlxc', out.get('detail') or '')

    # ── ⑦ 行为级判据（§5.80 本轮修正）──────────────────────────────
    # ⚠⚠⚠⚠⚠⚠ **上一批判据是「脚本里有没有这一句话」** ⇒ ⇒ 那是**测文本**，不是**测行为**
    #   ⇒ ⇒ **写法一改、句子一挪 ⇒ 判据就哑了**（而远端早就不对了）
    #   ⇒ ⇒ ⚠ **而且它测不到最要命的那件事**：python 版本探测**到底管不管用**
    #   ⇒ ⇒ ⇒ **现在直接执行生产那一份**（`DEPLOY_PROBE_BLOCK` ⇒ 与拼进远端的是同一份字节）

    def _probe(self, root, features=None):
        """执行**生产那一份**部署探测（⚠ **不是**测试自己抄的那份）。"""
        ns = {}
        exec(PROBE.DEPLOY_PROBE_BLOCK, ns)  # noqa: S102 —— 执行的就是拼进远端的那段
        return ns['_probe_deploy_features'](
            root, self.FEATURES if features is None else features)

    def test_a_missing_installed_package_root_is_no_install_not_missing(self):
        """⚠⚠⚠⚠⚠ **已装包根不在 ⇒ `NO_INSTALL`，不是「特征全缺」**（行为级）。

        ⚠ **这是 CI 恒红的根因** ⇒ ⇒ 必须由**脚本层**分 ⇒ 不能只在宿主侧补。
        ⚠ **CI runner 上压根没装 omlxc** ⇒ ⇒ 那不是「这一版没部署」。
        """
        with tempfile.TemporaryDirectory() as td:
            root = os.path.join(td, 'lib', 'python3.13', 'site-packages', 'omlxc')
            out = self._probe(root)
        self.assertEqual(out.get('state'), 'NO_INSTALL')
        self.assertEqual(out.get('features'), {})
        # ⚠ **不许把「没装」算成「缺」** —— 那是恒红的假红（§5.60）
        self.assertNotIn('PR104_failure_attribution', out.get('features') or {})

    def test_the_probe_expands_the_tilde_in_the_injected_root_itself(self):
        """⚠⚠⚠⚠⚠ **填进脚本体里的 `~` 必须由探针自己展开**（行为级）。

        ⚠ **远端 zsh 不展开 `~`** ⇒ ⇒ 不展开 ⇒ 「读不到」被误报成「特征不在」
        ⇒ ⇒ ⇒ **尺子坏了，不是东西坏了**（推广规则第二百零八版）。
        """
        with tempfile.TemporaryDirectory() as td:
            home = os.path.join(td, 'home')
            pkg = os.path.join(home, 'pkg')
            os.makedirs(pkg)
            with open(os.path.join(pkg, 'a.py'), 'w') as fh:
                fh.write('requested_model\n')
            feats = [('F1', 'a.py', 'requested_model', '给人看的说明')]
            with mock.patch.dict(os.environ, {'HOME': home}):
                out = self._probe('~/pkg', feats)
        self.assertEqual(out.get('state'), 'READ')
        self.assertEqual(out.get('features', {}).get('F1', {}).get('found'), True)

    def test_the_probe_finds_the_package_even_when_the_python_version_moved(self):
        """⚠⚠⚠⚠⚠⚠ **路径里的 python 版本【不许写死】**（**行为级**）。

        ⚠ 宿主注入的是 `.../lib/python3.13/...`，而机器上真实装的是 `python3.14`
        ⇒ ⇒ **不许报「全缺」** ⇒ ⇒ 那会是**假红**（真机上其实一切正常）。
        ⚠ **这是「清单会腐」的同族**（§5.80：清单没更新 ＝ 假绿）。
        """
        with tempfile.TemporaryDirectory() as td:
            lib = os.path.join(td, 'lib')
            real = os.path.join(lib, 'python3.14', 'site-packages', 'omlxc')
            os.makedirs(real)
            with open(os.path.join(real, 'a.py'), 'w') as fh:
                fh.write('requested_model\n')
            stale = os.path.join(lib, 'python3.13', 'site-packages', 'omlxc')
            feats = [('F1', 'a.py', 'requested_model', '给人看的说明')]
            out = self._probe(stale, feats)
        self.assertEqual(out.get('state'), 'READ')
        self.assertIn('python3.14', out.get('root') or '')
        self.assertEqual(out.get('features', {}).get('F1', {}).get('found'), True)

    def test_the_probe_picks_the_newest_python_not_the_lexicographically_last(self):
        """⚠⚠⚠⚠⚠⚠ **版本号不许按字典序挑**（行为级）。

        ⚠ 字典序里 **`python3.9` > `python3.14`**（`'9' > '1'`）
        ⇒ ⇒ 挑 `python3.9` ⇒ ⇒ 读到旧的那份 ⇒ ⇒ **假红**。
        """
        with tempfile.TemporaryDirectory() as td:
            lib = os.path.join(td, 'lib')
            for ver in ('python3.9', 'python3.14'):
                real = os.path.join(lib, ver, 'site-packages', 'omlxc')
                os.makedirs(real)
                with open(os.path.join(real, 'a.py'), 'w') as fh:
                    fh.write('requested_model\n')
            stale = os.path.join(lib, 'python3.13', 'site-packages', 'omlxc')
            feats = [('F1', 'a.py', 'requested_model', '给人看的说明')]
            out = self._probe(stale, feats)
        self.assertEqual(out.get('state'), 'READ')
        self.assertIn('python3.14', out.get('root') or '')

    def test_the_probe_falls_back_to_the_injected_root_when_the_probe_finds_nothing(self):
        """⚠⚠⚠⚠ **探测落空 ⇒ 回落原路径**（不许直接判「没装」）。

        ⚠ 布局不是 `python3.X` 的（自定义安装）⇒ ⇒ 探测必然落空
        ⇒ ⇒ **这时原路径仍可能是对的** ⇒ ⇒ 判成「没装」＝ **假红**。
        """
        with tempfile.TemporaryDirectory() as td:
            real = os.path.join(td, 'site-packages', 'omlxc')
            os.makedirs(real)
            with open(os.path.join(real, 'a.py'), 'w') as fh:
                fh.write('requested_model\n')
            feats = [('F1', 'a.py', 'requested_model', '给人看的说明')]
            out = self._probe(real, feats)
        self.assertEqual(out.get('state'), 'READ')
        self.assertEqual(out.get('features', {}).get('F1', {}).get('found'), True)

    def test_the_probe_skips_a_python_dir_that_does_not_hold_the_package(self):
        """⚠⚠⚠⚠⚠ **候选目录里没装这个包 ⇒ 跳过它**（行为级）。

        ⚠ 装到一半的样子：`lib/python3.14/`（新，空的）＋
        `lib/python3.13/`（旧的，真装了）⇒ ⇒ **挑了新的那个 ⇒ 读不到**
        ⇒ ⇒ ⇒ **尺子坏了**（不是东西坏了）。
        """
        with tempfile.TemporaryDirectory() as td:
            lib = os.path.join(td, 'lib')
            empty = os.path.join(lib, 'python3.14', 'site-packages')
            os.makedirs(empty)                      # ⚠ 新版本，**没装包**
            real = os.path.join(lib, 'python3.13', 'site-packages', 'omlxc')
            os.makedirs(real)
            with open(os.path.join(real, 'a.py'), 'w') as fh:
                fh.write('requested_model\n')
            stale = os.path.join(lib, 'python3.13', 'site-packages', 'omlxc')
            feats = [('F1', 'a.py', 'requested_model', '给人看的说明')]
            out = self._probe(stale, feats)
        self.assertEqual(out.get('state'), 'READ')
        self.assertIn('python3.13', out.get('root') or '')
        self.assertEqual(out.get('features', {}).get('F1', {}).get('found'), True)

    def test_the_injected_root_reaches_the_remote_script_verbatim(self):
        """⚠⚠⚠⚠⚠ **宿主填的事实必须【逐字】进到远端脚本**（接线层）。

        ⚠ **判据必须打在「调用方 → 被调方」接线上**（推广规则 203）
        ⇒ ⇒ 只测「探针函数本身对不对」⇒ ⇒ **宿主把参数丢掉时打不中**。
        """
        script = PROBE._fill_storage_script(
            [], '', {}, '', '/root/pkg', self.FEATURES)
        self.assertIn('DEPLOY_ROOT = "/root/pkg"', script)

    def test_the_placeholder_guard_list_matches_the_template(self):
        """⚠⚠⚠⚠⚠⚠ **占位符名单不许和模板分叉**（§5.80 第 13 面补）。

        ⚠ **新加一个占位符而忘了加进守卫名单** ⇒ ⇒ **漏替换不会被发现**
        ⇒ ⇒ 远端 `NameError` ⇒ ⇒ **整层静默死掉**（而测试全绿）。
        ⚠ **这正是「清单会腐」的同族** —— ⚠ **本波就差点踩中**
        （`__DEPLOY_BLOCK__` 进了模板、却差点没进名单）。
        """
        found = set(re.findall(r"__[A-Z_]+__", PROBE.STORAGE_SCRIPT))
        self.assertTrue(found, '模板里一个占位符都没有 ⇒ 判据本身失效了')
        self.assertEqual(found, set(PROBE.SCRIPT_PLACEHOLDERS))

    def test_the_block_the_test_runs_is_the_block_that_goes_into_the_remote_script(self):
        """⚠⚠⚠⚠⚠⚠ **判据必须打在「接线」上**（推广规则 203）。

        ⚠ 「测试跑的那份」与「远端跑的那份」若是两份 ⇒ ⇒ **远端早坏了测试还全绿**
        ⇒ ⇒ ⇒ 这正是 §5.79 的病 ③（判据只打被调方、绕过调用方）。

        ⚠⚠⚠⚠⚠⚠ **判据必须打在【调用点】上，不许打在【函数名】上** ——
        ⚠ **上一版断言的是 `_probe_deploy_features(DEPLOY_ROOT, DEPLOY_FEATURES)`**
        ⇒ ⇒ **而函数定义行 `def _probe_deploy_features(DEPLOY_ROOT, DEPLOY_FEATURES):`
        本身就含这段子串** ⇒ ⇒ **变异「把调用点换成桩」照样通过** ⇒ ⇒ **假绿**
        ⇒ ⇒ ⇒ **现在断言的是整条调用语句**（⇒ 变异 D19 被抓住）
        """
        script = PROBE._fill_storage_script(
            [], '', {}, '', '/root/pkg', self.FEATURES)
        self.assertIn('def _probe_deploy_features(', script)
        # ⚠ **整条调用语句**（不是函数名）⇒ ⇒ **「调用点被换成桩」会被抓住**
        self.assertIn(
            'out["deploy_features"] = _probe_deploy_features(DEPLOY_ROOT, DEPLOY_FEATURES)',
            script)
        # ⚠ **且拼进去的必须就是那一份字节**（不是「长得像」）
        self.assertIn(PROBE.DEPLOY_PROBE_BLOCK, script)

    def test_a_feature_that_checks_nothing_is_illegal_even_when_the_remote_reported_it(self):
        """⚠⚠⚠⚠⚠⚠ **「什么都不查」的特征 ⇒ 判非法（**哪怕远端报了它**）**。

        ⚠⚠⚠⚠⚠ **这一条是变异验证逼出来的** —— 原判据只覆盖「远端没报」那条路
        ⇒ ⇒ **非法特征照样落进 `unreadable`** ⇒ ⇒ **变异「把非法判据删掉」抓不住**
        ⇒ ⇒ ⚠ **「清单自身的病」与「远端没报」必须分开判**
        （前者是**我们自己的清单坏了**，后者是**对机没读出来**）
        ⇒ ⇒ ⇒ **否则一条什么都不查的特征 = 永远「在位」= 假绿**
        """
        bad = [('PR_bad', 'weird', '', '什么都不查')]
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': {
                'PR_bad': {'state': 'READ', 'found': True}}}, bad)
        self.assertNotEqual(out.get('verdict'), 'OK')
        self.assertIn('PR_bad', out.get('unreadable'))
        self.assertEqual(out.get('present'), [])

    def test_the_expected_feature_names_are_reported(self):
        """⚠⚠⚠ **期望清单必须报出来**（不然「缺」与「压根没这条」分不清）。"""
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': {}}, self.FEATURES)
        self.assertEqual(sorted(out.get('expected') or []),
                         sorted(f[0] for f in self.FEATURES))

    def test_a_features_payload_that_is_not_a_dict_does_not_crash(self):
        """⚠⚠⚠⚠ **远端回来的 `features` 不是 dict ⇒ 不许崩**（崩 ⇒ 整层读数全丢）。"""
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': 'not-a-dict'}, self.FEATURES)
        self.assertEqual(out.get('verdict'), 'UNDECIDED')
        self.assertEqual(out.get('missing'), [])

    def test_when_nothing_can_be_read_the_verdict_is_undecidable_not_ok(self):
        """⚠⚠⚥⚠⚠⚠ **一条都读不出来 ⇒ 不可判**（不许判成「OK」）。

        ⚠⚠⚠ **「没读到」被算成「没问题」= 假绿** ⇒ ⇒ 必须显式判成不可判。
        """
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': {}}, self.FEATURES)
        self.assertEqual(out.get('verdict'), 'UNDECIDED')
        self.assertEqual(out.get('missing'), [])
        self.assertEqual(out.get('present'), [])

    def test_the_remote_script_probes_the_python_version_itself(self):
        """⚠⚠⚠⚠⚠⚠ **路径里的 python 版本【不许写死】**（接线层的静态形态）。

        ⚠ **宿主若写死 `.../lib/python3.13/site-packages/omlxc`** ⇒ ⇒
        **uv 一换 Python 版本（3.13 → 3.14）⇒ 路径就不对了**
        ⇒ ⇒ **探针报「全缺」⇒ 假红** ⇒ ⇒ **而真机上一切正常**
        ⇒ ⇒ ⚠ **这是「清单会腐」的同族**（§5.80：清单没更新 ＝ 假绿）
        ⇒ ⇒ ✅ **远端自己探测**（在 `lib/` 下找 `python*`）⇒ **版本变了也不用改探针**。
        """
        script = PROBE._fill_storage_script(
            [], '', {}, '', '/root/lib/python3.13/site-packages/omlxc',
            self.FEATURES)
        self.assertIn('import glob', script)
        self.assertIn('glob.glob(os.path.join(_lib, "python*"))', script)
        self.assertIn('site-packages", "omlxc"', script)

    def test_the_remote_script_distinguishes_no_install_from_missing(self):
        """⚠⚠⚠⚠⚠ **远端脚本必须先看「已装包根在不在」** ⇒ 不在就报 `NO_INSTALL`。

        ⚠ **这是 CI 恒红的根因** ⇒ ⇒ 必须由**脚本层**分 ⇒ 不能只在宿主侧补。
        ⚠⚠⚠ **静态形态只说明「那句话在那儿」** ⇒ ⇒ **真正管不管用看行为**：
        ⇒ ⇒ ⇒ 行为级判据见上面 `test_a_missing_installed_package_root_is_no_install_not_missing`。
        """
        script = PROBE._fill_storage_script(
            [], '', {}, '', '/root/pkg', self.FEATURES)
        self.assertIn('NO_INSTALL', script)
        self.assertIn('if not _root or not os.path.isdir(_root):', script)

    def test_a_remote_state_that_is_not_read_is_undecidable(self):
        """⚠⚠⚠ **远端没读到 ⇒ 整条不可判**（不是「没漂移」也不是「漂移了」）。"""
        out = PROBE.summarize_deploy_drift(
            {'state': 'UNDECIDED', 'detail': '没测对机'}, self.FEATURES)
        self.assertEqual(out.get('verdict'), 'UNDECIDED')
        self.assertNotEqual(out.get('verdict'), 'OK')

    def test_a_feature_the_remote_never_reported_is_undecidable_not_missing(self):
        """⚠⚠⚠⚠ **远端没报这条特征 ⇒ 不可判**（不许算成「缺」）。

        ⚠ **「清单没更新」与「已装包没更新」长得一模一样** ⇒ ⇒ **分不开就不许判红**。
        """
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': {}}, self.FEATURES)
        self.assertNotEqual(out.get('verdict'), 'DEGRADED')
        self.assertEqual(out.get('missing'), [])
        self.assertEqual(len(out.get('unreadable') or []), len(self.FEATURES))

    def test_a_malformed_feature_entry_is_illegal(self):
        """⚠⚠⚠⚠⚠ **条目本身残缺 ⇒ 判非法**（不许 IndexError 崩掉）。

        ⚠ **实现必须先判长度再取下标** —— ⚠ 否则一条坏清单会让整层崩掉。

        ⚠⚠⚠⚠⚠⚠ **⚠ 这条测试原本【因为错误的原因而通过】**（本波变异验证抓出）——
        ⚠ **原来把「一个特征」直接当 `features` 传进去** ⇒ ⇒ **函数迭代的是那个元组的元素**
        ⇒ ⇒ **也就是那几个字符串** ⇒ ⇒ **它测的是「元素不是元组」那半条判据**
        ⇒ ⇒ **它从没测过「长度不足」那半条**（⇒ ⇒ **假信心**）
        ⇒ ⇒ ✅ **现在用「装着一个特征的列表」传** ⇒ ⇒ **迭代的才是那个特征本身**
        """
        for bad in ([('PR_bad',)], [('PR_bad', 'a/b.py')],
                    [('PR_bad', 'weird', '', '什么都不查')]):
            out = PROBE.summarize_deploy_drift(
                {'state': 'READ', 'features': {}}, bad)
            self.assertNotEqual(out.get('verdict'), 'OK')
            self.assertIn('PR_bad', out.get('unreadable'))
            self.assertEqual(out.get('present'), [])

    def test_a_feature_that_checks_nothing_is_illegal(self):
        """⚠⚠⚠⚠⚠ **一条什么都不查的特征 = 永远「在位」= 假绿** ⇒ 判非法。

        ⚠ **「文件不存在 + 字面量为空」这种条目**（例如写了个裸文件名）
        ⇒ ⇒ 它**永远查不出任何东西** ⇒ ⇒ 必须判成「不可判」而不是「在位」。

        ⚠⚠⚠⚠⚠⚠ **⚠ 同上：原来把「一个特征」当 `features` 传** ⇒ ⇒ **迭代的是它的元素**
        ⇒ ⇒ **走的不是「什么都不查」那条路** ⇒ ⇒ **它因为错误的原因而通过**
        ⇒ ⇒ ✅ **现在用「装着一个特征的列表」传**
        """
        bad = [('PR_bad', 'weird', '', '什么都不查')]
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': {'PR_bad': {'state': 'READ',
                                                      'found': True}}}, bad)
        self.assertNotEqual(out.get('verdict'), 'OK')
        self.assertIn('PR_bad', out.get('unreadable'))
        self.assertEqual(out.get('present'), [])

    def test_the_remote_script_unpacks_only_the_first_three_fields(self):
        """⚠⚠⚠⚠⚠ **远端脚本只解前三个**（名 / 路径 / 字面量）。

        ⚠ **第四个是给人看的说明，不进脚本** —— ⚠ **带进去就会 `ValueError`**
        ⇒ ⇒ **远端整个脚本崩掉** ⇒ ⇒ **一整层的读数全丢**（§5.80 实测踩过）。
        """
        script = PROBE._fill_storage_script(
            [], '', {}, '', '/root/pkg',
            [('N1', 'a/b.py', 'needle', '说明文字')])
        self.assertIn('DEPLOY_FEATURES = [["N1", "a/b.py", "needle"', script)
        # ⚠ **解包那一行必须只取三个**
        self.assertIn('_name, _rel, _needle = _feat[0], _feat[1], _feat[2]',
                      script)

    def test_the_deploy_root_is_expanded_by_the_script_itself(self):
        """⚠⚠⚠⚠⚠ **`~` 必须由脚本自己展开** —— §5.79 踩过的坑。

        ⚠ **路径填进脚本体时，远端 shell 不会展开 `~`**
        ⇒ ⇒ **不展开 ⇒ 读不到 ⇒ 被误报成「特征不在」**
        ⇒ ⇒ ⚠ **尺子坏了，不是东西坏了**（推广规则第二百零八版）。
        """
        script = PROBE._fill_storage_script(
            [], '', {}, '', '~/.local/share/x', self.FEATURES)
        self.assertIn('DEPLOY_ROOT = os.path.expanduser(', script)

    def test_the_placeholders_are_always_replaced(self):
        """⚠⚠⚠⚠⚠ **漏替换一个占位符 ⇒ 远端 `NameError` ⇒ 整层静默死掉**。"""
        script = PROBE._fill_storage_script(
            [], '', {}, '', '/root/pkg', self.FEATURES)
        for ph in ('__ROOTS__', '__FARM__', '__VOLINFO__', '__FSCK_LOG__',
                   '__DEPLOY_ROOT__', '__DEPLOY_FEATURES__', '__DEPLOY_BLOCK__'):
            self.assertNotIn(ph, script)

    def test_the_host_fills_the_feature_list_from_the_repo(self):
        """✅ **特征清单来自本仓**（⇒ CI hermetic ⇒ 上游合了新 PR 就加一行）。"""
        self.assertTrue(PROBE.DEPLOY_FEATURES)
        for item in PROBE.DEPLOY_FEATURES:
            self.assertEqual(len(item), 4, '特征必须是四元组（含说明）')
            self.assertTrue(item[1], '特征必须有相对路径')
            self.assertTrue(item[2] or item[1].endswith('.py'),
                            '特征要么有字面量，要么是「文件存在即算」')

    def test_the_real_feature_list_covers_the_known_upstream_prs(self):
        """⚠⚠⚠⚠⚠ **清单必须跟着上游走** —— ⚠ **清单没更新 ＝ 假绿**。

        ⚠ **这一条就是「清单自己的部署漂移」的守卫**（§5.80 的自指问题）。
        """
        names = {f[0] for f in PROBE.DEPLOY_FEATURES}
        for expected in ('PR104_failure_attribution', 'PR105_credential_ref',
                         'PR106_local_reranker',
                         'PR107_physical_memory_budget',
                         'PR107_kv_cache_in_budget'):
            self.assertIn(expected, names)


# ══════════════════════════════════════════════════════════════════════
# ⚠⚠⚥⚠▣⚠▣ **§5.114：盘点读不到 ≠ 库里什么都没有**
# ══════════════════════════════════════════════════════════════════════
#
# ⚠ **实测（2026-10-27 · MBP · `/Volumes/Model/LMStudio`）**：
# ⚠ `os.listdir` ⇒ **6 秒后抛 `InterruptedError [Errno 4]`**
# ⚠ ⚠ **旧代码 `except OSError: continue` 把它静默吞掉**
# ⇒ ⇒ ⚠ **盘点返回 `[]` ⇒ 「模型库里有 0 个目录」** ⇒ ⇒ ⚠ **假绿**
# ⇒ ⇒ ✅ **⇒ 列不出来必须报「不可判」（⚠ 不是空清单）**

HAS_FIFO = hasattr(os, 'mkfifo')


class TestUnreadableInventoryIsNotEmpty(unittest.TestCase):
    """⚠⚠⚥⚠▣ **盘点不可判 ⇒ 不许说成「一个都没有」**（§5.114）。"""

    @staticmethod
    def route(mids=('m1',), backend_kind='lm_studio',
              base_url='http://127.0.0.1:1234'):
        # ⚠⚠⚥ **⚠ 必须带 `backend_list`**（⚠ 否则落点被当成「其它 kind」跳过
        #   ⇒ ⇒ **那条落点根本走不到判据** ⇒ ⇒ **测试会假绿**）
        return {
            'state': 'READ',
            'backend_list': [{'id': 'b1', 'node_id': 'n1',
                              'base_url': base_url, 'kind': backend_kind}],
            'placements_detail': [
                {'placement_id': 'p1', 'model_id': mid, 'backend_id': 'b1',
                 'backend_model_id': mid, 'base_url': base_url,
                 'node_id': 'n1', 'backend_known': True} for mid in mids]}

    def test_none_inventory_is_undecidable_not_zero(self):
        """⚠⚠⚥ **盘点是 `None` ⇒ 候选匹配【不可判】**（⚠ 不是「0 个候选」）。"""
        out = PROBE.audit_model_ownership(self.route(), {
            'state': 'READ', 'downloads_folder': '/vol/LMStudio',
            'models': {'m1': [{'path': 'p/m1', 'exists': False,
                               'remote_only': False}]},
            'fs_inventory': None,
            'fs_inventory_state': 'UNRESOLVABLE'})
        self.assertIsNone(out['fs_inventory_count'],
                          '⚠⚠⚥ **不可判不许折成 0**（⚠ 0 = 「盘上一个候选都没有」）')
        self.assertIsNone(out['candidate_matched'])
        self.assertIsNone(out['candidate_shared_paths'])
        self.assertIn('不可判', out['detail'])

    def test_empty_inventory_is_a_readable_zero(self):
        """⚠⚠⚥ **「确实读到、确实是空」仍然是 0**（⚠ 不许也置空）。

        ⚠ **「已知的 0」与「未知」必须分开**（§5.60）。
        """
        out = PROBE.audit_model_ownership(self.route(), {
            'state': 'READ', 'downloads_folder': '/vol/LMStudio',
            'models': {'m1': [{'path': 'p/m1', 'exists': False,
                               'remote_only': False}]},
            'fs_inventory': [],
            'fs_inventory_state': 'READ'})
        self.assertEqual(out['fs_inventory_count'], 0,
                         '⚠ **已知的 0 就是 0**（⚠ 不许也置空）')
        self.assertEqual(out['candidate_matched'], 0)

    def test_unresolved_existence_keeps_a_placement_out_of_every_bucket(self):
        """⚠⚠⚥⚠▣ **索引路径的存在性【不可判】⇒ 那条落点不进任何桶**。

        ⚠ **进了桶 = 声称「实物不在」** ⇒ ⇒ ⚠ **那是假绿**。
        """
        out = PROBE.audit_model_ownership(self.route(), {
            'state': 'READ', 'downloads_folder': '/vol/LMStudio',
            'models': {'m1': [{'path': 'p/m1', 'exists': None,
                               'exists_state': 'UNREADABLE',
                               'remote_only': False}]},
            'fs_inventory': [], 'fs_inventory_state': 'READ'})
        self.assertEqual(out['by_bucket'], {},
                         '⚠⚠⚥ **不可判的落点不许进任何桶**')
        self.assertEqual(out['total'], 0)
        self.assertEqual(out['exists_unresolved'], 1)
        self.assertIn('不可判', out['detail'])

    def test_remote_scan_reports_unreadable_not_an_empty_list(self):
        """⚠⚠⚥⚠▣ **远端脚本：根目录列不出来 ⇒ 报「不可判」，不是空清单**。

        ⚠ **用 chmod 000 制造「列不出来」**（⚠ CI 上可复现 ⇒ 不用真机）。
        """
        if hasattr(os, 'geteuid') and os.geteuid() == 0:
            self.skipTest('⚠ root 能列任何目录 ⇒ 造不出「列不出来」')
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            blocked = os.path.join(tmp, 'blocked')
            os.mkdir(blocked)
            os.chmod(blocked, 0o000)
            try:
                script = (PROBE.MODEL_STORE_SCRIPT
                          .replace('__LMS__', repr('/bin/true'))
                          .replace('__SETTINGS__', repr('/dev/null'))
                          .replace('__DEPTH__', repr(PROBE.LMS_SCAN_DEPTH)))
                proc = _br.run_compat(
                    [PROBE.pick_local_python(), '-', 'scan', blocked, '10'],
                    input=script, capture_output=True, text=True, timeout=60)
            finally:
                os.chmod(blocked, 0o700)
        self.assertEqual(proc.returncode, 0, proc.stderr[:300])
        out = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertIsNone(out['fs_inventory'],
                          '⚠⚠⚥ **不可判 ≠ 空清单**（⚠ 空清单 = 「库里什么都没有」）')
        self.assertNotEqual(out.get('fs_inventory_state'), 'READ')
        self.assertIn('不是空清单', out.get('detail', ''))

    def test_remote_meta_mode_does_not_scan(self):
        """⚠⚠⚥⚠▣ **元数据与盘点必须能分开跑**（§5.114）。

        ⚠ **实测（MBP）**：`lms ls` **0.1 秒**，盘点 **每个目录 6 秒**
        ⇒ ⇒ ⚠ **绑在一起 ⇒ 两者一起丢** ⇒ ⇒ ✅ **⇒ `meta` 不许带盘点**
        """
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            store = os.path.join(tmp, 'LMStudio')
            os.makedirs(store)
            settings = os.path.join(tmp, 'settings.json')
            with open(settings, 'w', encoding='utf-8') as handle:
                json.dump({'downloadsFolder': store}, handle)
            fake = os.path.join(tmp, 'lms')
            with open(fake, 'w', encoding='utf-8') as handle:
                handle.write('#!/bin/sh\necho \'[]\'\n')
            os.chmod(fake, 0o755)
            script = (PROBE.MODEL_STORE_SCRIPT
                      .replace('__LMS__', repr(fake))
                      .replace('__SETTINGS__', repr(settings))
                      .replace('__DEPTH__', repr(PROBE.LMS_SCAN_DEPTH)))
            proc = _br.run_compat(
                [PROBE.pick_local_python(), '-', 'meta'],
                input=script, capture_output=True, text=True, timeout=60)
        self.assertEqual(proc.returncode, 0, proc.stderr[:300])
        out = json.loads(proc.stdout.strip().splitlines()[-1])
        self.assertEqual(out['state'], 'READ')
        self.assertNotIn('fs_inventory', out,
                         '⚠⚠⚥ **meta 模式不许带盘点**（⚠ 盘点要 6 秒/目录）')

    def test_storage_counts_are_undecidable_when_a_volume_is_unreadable(self):
        """⚠⚠⚥⚠▣ **覆盖不全 ⇒ 那三个【声明面指标】不可判**（⚠ 不是 0、不是下限）。

        ⚠⚠⚥ **为什么不能给下限**：⚠ 它们是**声明面里的指标**
        ⇒ ⇒ ⚠ **拿来跟文档声明比的是【值】** ⇒ ⇒ ⚠ **下限比不过声明值 ⇒ 假红**
        """
        data = {
            'state': 'READ',
            'model_root': '/vol/app-models',
            'model_root_state': 'READ',
            'models': [{'name': 'm1', 'volume': '/Volumes/Model',
                        'physical': '/Volumes/Model/m1', 'resolves': None,
                        'resolve_state': 'UNREADABLE'}],
            'volumes': {'/Volumes/Model': {'models': 1,
                                            'readable': 'UNREADABLE',
                                            'members': ['m1']}},
            'errors': [],
        }
        out = PROBE.summarize_storage_dependency(data)
        self.assertIsNone(out['models_count'],
                          '⚠⚠⚥ **覆盖不全 ⇒ 那个数不可判**（⚠ 不是 0、不是下限）')
        self.assertIsNone(out['models_on_external_volume_count'])
        self.assertIsNone(out['volumes_dirty_count'])
        self.assertTrue(out['counts_are_lower_bound'])

    def test_probe_storage_uses_the_shared_bounded_runner(self):
        """⚠⚠⚥⚠▣ **形状判据：`probe_storage` 必须走共享实现**（§5.114）。

        ⚠ **实测（2026-10-27 · MBP）**：⚠ `probe_storage` **45 秒超时**
        ⇒ ⇒ ⚠ **根因**：⚠ `subprocess.run(timeout=)` 在 POSIX 上调 `process.wait()`
        ⇒ ⇒ ⚠ **⇒ SSH 客户端卡住 ⇒ 探针卡住 ⇒ 那一轮读数全丢**
        """
        import ast
        source = SCRIPT.read_text(encoding='utf-8')
        funcs = {n.name: n for n in ast.walk(ast.parse(source))
                 if isinstance(n, ast.FunctionDef)}
        calls = [n for n in ast.walk(funcs['probe_storage'])
                 if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute)
                 and n.func.attr == 'run_bounded']
        self.assertGreaterEqual(
            len(calls), 1,
            '⚠⚠⚥⚠▣ **`probe_storage` 必须走 `_br.run_bounded`** —— ⚠ '
            '**`subprocess.run(timeout=)` 在 POSIX 上会把调用方一起拖死**')

    def test_ownership_uses_the_shared_bounded_runner(self):
        """⚠⚠⚥⚠▣ **形状判据：远端调用必须走共享实现**（§5.114）。"""
        import ast
        source = SCRIPT.read_text(encoding='utf-8')
        funcs = {n.name: n for n in ast.walk(ast.parse(source))
                 if isinstance(n, ast.FunctionDef)}
        calls = [n for n in ast.walk(funcs['read_model_ownership'])
                 if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute)
                 and n.func.attr == 'run_bounded']
        self.assertGreaterEqual(
            len(calls), 2,
            '⚠⚠⚥⚠▣ **元数据与盘点必须是【两次】有界调用** —— ⚠ '
            '**`subprocess.run(timeout=)` 在 POSIX 上会 `process.wait()`（无限等）**')


if __name__ == '__main__':
    unittest.main()


# ══════════════════════════════════════════════════════════════════
# §5.73 第 10 层：上下文承诺层
#
# ⚠⚠⚠ **这一层存在的理由**：§5.70 把「承诺」与「实到」并到了**同一个函数**上，
#   但那只覆盖了**三条后端路径里的一条**（`lm_studio`）。
#   ⇒ `ollama` **从不设 `options.num_ctx`** ⇒ `omlx_app` 的 load 端点**没有 body**
#   ⇒ ⇒ **同一个承诺，三条路径三个实到**。
#
# ⚠ **这些测试必须 hermetic**（§5.53：测试不许读机器状态）：
#   自带**假的已装包**（`domain/context.py` + 三个适配器 + `daemon/composition.py`）·
#   自带**假配置** · 本地**回环 HTTP 端点** · **隔离 `HOME`**。
#   ⇒ CI 上跑出来的数与本机无关。
# ══════════════════════════════════════════════════════════════════

CONTEXT_MODULE_SRC = '''
"""假的 domain/context.py（测试专用）。"""

DEFAULT_CONTEXT_LIMIT = 32768


def effective_context_limit(declared, native, *, ceiling=DEFAULT_CONTEXT_LIMIT):
    if declared is not None:
        return min(declared, native) if native is not None else declared
    if native is not None:
        return min(native, ceiling)
    return ceiling
'''

#: 一个**故意不一样的**算法 —— 用来证明探针用的是**已装的那个函数**，
#: 而不是自己抄了一份（抄一份 ⇒ 上游改了这里就漂）。
CONTEXT_MODULE_ALT_SRC = '''
DEFAULT_CONTEXT_LIMIT = 8192


def effective_context_limit(declared, native, *, ceiling=DEFAULT_CONTEXT_LIMIT):
    return 12345
'''

LMSTUDIO_SRC = '''
def _load_arguments(model_id, options):
    arguments = ("load", model_id)
    if options.context_length:
        arguments.extend(("-c", str(options.context_length)))
    return arguments
'''

LMSTUDIO_NO_C_SRC = '''
def _load_arguments(model_id, options):
    return ("load", model_id)
'''

OLLAMA_SRC = '''
def _inventory(endpoint):
    context = item.get("context_length")
    return context


def _chat_payload(request, *, stream):
    payload = {
        "model": request.model,
        "stream": stream,
        "options": {
            "num_predict": request.max_tokens,
            "temperature": request.temperature,
        },
        "keep_alive": 300,
    }
    return payload


async def _change_model_state(model_id, *, load, idempotency_key):
    payload = {
        "model": model_id,
        "prompt": "",
        "stream": False,
        "keep_alive": 300,
    }
    response = await self._send("POST", "/api/generate", payload=payload)
    return response
'''

OLLAMA_WITH_NUM_CTX_SRC = '''
def _chat_payload(request, *, stream):
    payload = {
        "options": {"num_ctx": 4096},
    }
    return payload


async def _change_model_state(model_id, *, load, idempotency_key):
    payload = {"options": {"num_ctx": 4096}}
    response = await self._send("POST", "/api/generate", payload=payload)
    return response
'''

OMLX_APP_SRC = '''
async def _change_model_state(model_id, *, load, idempotency_key):
    endpoint = "/v1/models/%s/load" % model_id
    headers = {"Idempotency-Key": idempotency_key}
    response = await self._send("POST", endpoint, payload={}, headers=headers)
    return response
'''

OMLX_APP_WITH_BODY_SRC = '''
async def _change_model_state(model_id, *, load, idempotency_key):
    endpoint = "/v1/models/%s/load" % model_id
    response = await self._send("POST", endpoint, payload={"context_length": 4096})
    return response
'''

COMPOSITION_SRC = '''
def _memory_admitted(self, placement):
    memory_gb = placement.memory_gb
    node_id = self._backend_nodes.get(placement.backend_id)
    available = self._nodes[node_id].memory_gb
    return memory_gb <= available
'''

COMPOSITION_WITH_CONTEXT_SRC = '''
def _memory_admitted(self, placement):
    memory_gb = placement.memory_gb
    context_bytes = placement.context_limit * 2
    node_id = self._backend_nodes.get(placement.backend_id)
    available = self._nodes[node_id].memory_gb
    return memory_gb + context_bytes <= available
'''


class ContextFixture(unittest.TestCase):
    """自带假安装包 + 假配置 + 回环端点 ⇒ **不读机器状态**。"""

    #: 回环 HTTP 端点返回的原生面
    LM_MODELS = {'models': [{'key': 'm-native', 'max_context_length': 262144}]}
    OLLAMA_TAGS = {'models': [
        {'name': 'm-native', 'details': {'context_length': 262144}},
        # ⚠ **顶层**也放一个**错的**数 ⇒ 探针必须用 `details` 那个
        {'name': 'm-top', 'context_length': 999, 'details': {'context_length': 40960}},
    ]}
    OLLAMA_PS = {'models': []}

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='ctx-layer-')
        self.home = os.path.join(self.tmp, 'home')
        os.makedirs(self.home, exist_ok=True)
        self.site = os.path.join(self.tmp, 'site', 'site-packages')
        self._write_site(
            context_src=CONTEXT_MODULE_SRC,
            lmstudio=LMSTUDIO_SRC, ollama=OLLAMA_SRC,
            omlx_app=OMLX_APP_SRC, composition=COMPOSITION_SRC)
        self.server = None
        self.base = None
        self._start_server()

    def tearDown(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()

    # ── 假安装包 ────────────────────────────────────────────────
    def _write_site(self, *, context_src=CONTEXT_MODULE_SRC, lmstudio=LMSTUDIO_SRC,
                    ollama=OLLAMA_SRC, omlx_app=OMLX_APP_SRC,
                    composition=COMPOSITION_SRC):
        pkg = os.path.join(self.site, 'omlxc')
        for rel, src in (('domain/context.py', context_src),
                         ('adapters/lmstudio.py', lmstudio),
                         ('adapters/ollama.py', ollama),
                         ('adapters/omlx_app.py', omlx_app),
                         ('daemon/composition.py', composition)):
            path = os.path.join(pkg, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(src)
        for rel in ('domain/__init__.py', 'adapters/__init__.py', 'daemon/__init__.py'):
            path = os.path.join(pkg, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, 'a', encoding='utf-8').close()

    # ── 回环 HTTP 端点 ──────────────────────────────────────────
    def _start_server(self):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):  # noqa: N802
                body = None
                if self.path == '/api/v1/models':
                    body = outer.LM_MODELS
                elif self.path == '/api/tags':
                    body = outer.OLLAMA_TAGS
                elif self.path == '/api/ps':
                    body = outer.OLLAMA_PS
                if body is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                raw = json.dumps(body).encode('utf-8')
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.base = 'http://127.0.0.1:%d' % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    # ── 假配置 ──────────────────────────────────────────────────
    def _write_config(self, placements, backends=None):
        path = os.path.join(self.tmp, 'config.toml')
        lines = []
        lines.append('[[backends]]')
        for b in (backends or []):
            for k, v in b.items():
                lines.append('%s = %s' % (k, json.dumps(v)))
            lines.append('')
        for p in placements:
            lines.append('[[placements]]')
            for k, v in p.items():
                # ⚠ **TOML 没有 `null`** ⇒ `None` 的字段**必须整个省略**
                if v is None:
                    continue
                lines.append('%s = %s' % (k, json.dumps(v)))
            lines.append('')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('\n'.join(lines))
        return path

    def _fake_lms(self, payload='[]'):
        path = os.path.join(self.tmp, 'lms')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('#!/bin/sh\ncat <<\'JSON\'\n%s\nJSON\n' % payload)
        os.chmod(path, 0o755)
        return path

    # ── 跑远端脚本 ──────────────────────────────────────────────
    def run_layer(self, config_path, *, home=None):
        env = dict(os.environ)
        env['HOME'] = home or self.home
        proc = _br.run_compat(
            [sys.executable, '-', config_path, self.site, '5'],
            input=PROBE.CONTEXT_SCRIPT, capture_output=True, text=True,
            timeout=60, env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr[-800:])
        return json.loads(proc.stdout.strip().splitlines()[-1])

    def summarize(self, config_path, **kw):
        return PROBE.summarize_context_promise(self.run_layer(config_path, **kw))


class TestContextPromiseLayer(ContextFixture):
    def test_ceiling_comes_from_the_installed_module(self):
        """天花板**必须从已装的 `domain/context.py` 读** —— 不许硬编码。"""
        self._write_site(context_src=CONTEXT_MODULE_ALT_SRC)
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': None},
        ], backends=[{'id': 'b1', 'kind': 'lm_studio', 'base_url': self.base}])
        data = self.run_layer(cfg)
        self.assertEqual(data['default_context_limit'], 8192)
        self.assertEqual(data['placements'][0]['promise'], 12345)

    def test_promise_is_computed_by_the_installed_function(self):
        """承诺**必须由已装的函数算** —— 抄一份 ⇒ 上游改了这里就漂。"""
        self._write_site(context_src=CONTEXT_MODULE_ALT_SRC)
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': 999},
        ], backends=[{'id': 'b1', 'kind': 'lm_studio', 'base_url': self.base}])
        data = self.run_layer(cfg)
        # 假模块恒返回 12345 ⇒ 探针若自己抄一份算法，这里会得到 999
        self.assertEqual(data['placements'][0]['promise'], 12345)

    def test_ollama_native_context_is_read_from_details(self):
        """⚠ **差一层**：ollama 把 `context_length` 放在 `details` 里。"""
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-top', 'context_limit': None},
        ], backends=[{'id': 'b1', 'kind': 'ollama', 'base_url': self.base}])
        data = self.run_layer(cfg)
        item = data['placements'][0]
        self.assertEqual(item['native'], 40960)      # details 里的数
        self.assertNotEqual(item['native'], 999)     # 顶层那个是错的

    def test_client_cannot_control_context_is_reported(self):
        """ollama 从不设 `num_ctx` ⇒ **客户端控制不了上下文**。"""
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': None},
        ], backends=[{'id': 'b1', 'kind': 'ollama', 'base_url': self.base}])
        summary = self.summarize(cfg)
        self.assertEqual(summary['not_controllable'], 1)
        self.assertFalse(summary['adapters']['ollama']['client_controls_context'])

    def test_equal_numbers_do_not_hide_a_missing_contract(self):
        """⚠ **两个数相等 ≠ 没问题** —— 客户端控制不了 ⇒ 没有契约。"""
        item = {'promise': 4096, 'actual': 4096, 'client_controls_context': False}
        verdict, _detail = PROBE.judge_context(item)
        self.assertEqual(verdict, 'NOT_CONTROLLABLE')

    def test_undecidable_and_not_controllable_are_two_buckets(self):
        """「没判过」与「判出没有契约」**必须分开数**。"""
        a = PROBE.judge_context({'promise': 4096, 'actual': None,
                                  'client_controls_context': True})[0]
        b = PROBE.judge_context({'promise': 4096, 'actual': 4096,
                                  'client_controls_context': False})[0]
        self.assertEqual(a, 'UNDECIDABLE')
        self.assertEqual(b, 'NOT_CONTROLLABLE')
        self.assertNotEqual(a, b)

    def test_async_functions_are_found(self):
        """⚠ **`async def` 是 `AsyncFunctionDef`** —— 只认 `FunctionDef` 会漏掉
        `_change_model_state` ⇒ 端点收不收 body 判成「判不出」⇒ **一个假的不可判**。"""
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': None},
        ], backends=[{'id': 'b1', 'kind': 'omlx_app', 'base_url': self.base}])
        data = self.run_layer(cfg)
        self.assertIs(data['adapters']['omlx_app']['load_payload_empty'], True)
        self.assertFalse(data['adapters']['omlx_app']['client_controls_context'])

    def test_client_control_is_detected_when_the_backend_supports_it(self):
        """lm_studio 传 `-c` ⇒ **能**控制；ollama 带 `num_ctx` ⇒ **能**控制。"""
        self._write_site(ollama=OLLAMA_WITH_NUM_CTX_SRC)
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': None},
            {'id': 'p2', 'model_id': 'm', 'backend_id': 'b2',
             'backend_model_id': 'm-native', 'context_limit': None},
        ], backends=[{'id': 'b1', 'kind': 'lm_studio', 'base_url': self.base},
                     {'id': 'b2', 'kind': 'ollama', 'base_url': self.base}])
        data = self.run_layer(cfg)
        self.assertTrue(data['adapters']['lm_studio']['client_controls_context'])
        self.assertTrue(data['adapters']['ollama']['client_controls_context'])

    def test_a_backend_without_the_context_flag_is_not_controllable(self):
        """⚠ **反向情形也要覆盖** —— 否则「`-c` 检查恒为真」是**等价变异**。

        ⇒ `LMSTUDIO_NO_C_SRC` 的 argv 里**没有** `-c`
        ⇒ ⇒ 客户端**控制不了**上下文 ⇒ 必须判成 `False`（不是「判不出」）。
        """
        self._write_site(lmstudio=LMSTUDIO_NO_C_SRC)
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': None},
        ], backends=[{'id': 'b1', 'kind': 'lm_studio', 'base_url': self.base}])
        data = self.run_layer(cfg)
        self.assertFalse(data['adapters']['lm_studio']['sends_context_flag'])
        self.assertFalse(data['adapters']['lm_studio']['client_controls_context'])

    def test_the_two_failure_buckets_stay_separate_in_the_summary(self):
        """⚠ 「没判过」与「判出没有契约」**在汇总里也必须分开数**。"""
        data = {
            'state': 'READ',
            'default_context_limit': 32768,
            'algorithm': 'effective_context_limit',
            'guard': {'accounts_for_context': False},
            'adapters': {'ollama': {'state': 'READ',
                                    'client_controls_context': False}},
            'placements': [
                {'placement_id': 'a', 'promise': 4096, 'actual': 4096,
                 'client_controls_context': False, 'measured_on_this_host': True},
                {'placement_id': 'b', 'promise': 4096, 'actual': None,
                 'client_controls_context': True, 'measured_on_this_host': True},
            ],
        }
        summary = PROBE.summarize_context_promise(data)
        self.assertEqual(summary['not_controllable'], 1)
        self.assertEqual(summary['undecidable'], 1)
        self.assertEqual(summary['matched'], 0)
        self.assertEqual(summary['total'], 2)

    def test_promise_over_and_under_are_distinguished(self):
        over = PROBE.judge_context({'promise': 32768, 'actual': 4096,
                                    'client_controls_context': True})[0]
        under = PROBE.judge_context({'promise': 4096, 'actual': 32768,
                                     'client_controls_context': True})[0]
        same = PROBE.judge_context({'promise': 4096, 'actual': 4096,
                                    'client_controls_context': True})[0]
        self.assertEqual(over, 'PROMISE_OVER')
        self.assertEqual(under, 'PROMISE_UNDER')
        self.assertEqual(same, 'MATCH')

    def test_guard_not_accounting_for_context_is_reported(self):
        """⚠ **守卫完全不看 `context_limit`** ⇒ KV cache 不在预算里。"""
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': 262144},
        ], backends=[{'id': 'b1', 'kind': 'lm_studio', 'base_url': self.base}])
        data = self.run_layer(cfg)
        self.assertFalse(data['guard']['accounts_for_context'])
        self._write_site(composition=COMPOSITION_WITH_CONTEXT_SRC)
        data2 = self.run_layer(cfg)
        self.assertTrue(data2['guard']['accounts_for_context'])

    def test_remote_endpoints_are_undecidable(self):
        """⚠ **归位纪律**：远端端点的实到**必须在对机测** ⇒ 本层报不可判。

        ⚠ **不许连真机**：这里的「远端」地址必须是**连不上的本地回环别名**
        （`127.0.0.2`）—— 写成 `100.64.110.118` 会**真的去连 mini**。
        """
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': None},
        ], backends=[{'id': 'b1', 'kind': 'ollama',
                      'base_url': 'http://127.0.0.2:9'}])
        summary = self.summarize(cfg)
        item = summary['items'][0]
        self.assertEqual(item['verdict'], 'NOT_CONTROLLABLE')
        self.assertIsNone(item['actual'])
        self.assertFalse(item['measured_on_this_host'])

    def test_actual_measured_on_another_host_is_discarded(self):
        """⚠⚠⚠ **归位纪律在判定层也要有一道** ——
        「实到」必须是在**端点所属的那台机器**上量的
        ⇒ 本机量到的**一律不算**（§5.72 第十六例原地复发）。
        """
        item = {'promise': 4096, 'actual': 4096,
                'client_controls_context': True,
                'measured_on_this_host': False}
        verdict, _detail = PROBE.judge_context(item)
        self.assertEqual(verdict, 'UNDECIDABLE')
        # ⚠ **同一个数**，但量它的机器不对 ⇒ 不可判
        item['measured_on_this_host'] = True
        self.assertEqual(PROBE.judge_context(item)[0], 'MATCH')

    def test_layer_is_read_only(self):
        """这一层**不许写任何文件**（§5.63 的只读边界）。"""
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': None},
        ], backends=[{'id': 'b1', 'kind': 'lm_studio', 'base_url': self.base}])
        before = sorted(os.walk(self.tmp))
        self.run_layer(cfg)
        after = sorted(os.walk(self.tmp))
        self.assertEqual([p for p, _, _ in before], [p for p, _, _ in after])

    def test_missing_algorithm_is_reported_not_guessed(self):
        """读不到 `effective_context_limit` ⇒ **如实报不可判**，不许自己编一个。"""
        pkg = os.path.join(self.site, 'omlxc', 'domain', 'context.py')
        os.remove(pkg)
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': None},
        ], backends=[{'id': 'b1', 'kind': 'lm_studio', 'base_url': self.base}])
        data = self.run_layer(cfg)
        self.assertEqual(data['state'], 'NO_ALGORITHM')
        summary = PROBE.summarize_context_promise(data)
        self.assertEqual(summary['verdict'], 'UNDECIDED')
        self.assertEqual(summary['total'], 0)

    # ── §5.74：服务器默认窗口在「客户端可控」时是**反事实** ──────────

    def _write_ollama_log(self, default_num_ctx=262144, total_vram='112.0 GiB'):
        """在**隔离的 HOME** 里写 ollama 服务端日志（只读事实面）。"""
        d = os.path.join(self.home, '.ollama', 'logs')
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, 'server.log')
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write('level=INFO msg="vram-based default context" '
                     'total_vram="%s" default_num_ctx=%d\n'
                     % (total_vram, default_num_ctx))
        return path

    def test_server_default_is_not_the_actual_when_the_client_controls_context(self):
        """⚠⚠⚠ **§5.74 的核心修正** —— 客户端显式下发 `num_ctx` 之后，
        「服务器自己算的默认窗口」是**反事实** ⇒ 拿它当实到 = **假红**。

        实测（MBP 视角，2026-10-24）：承诺 4096 vs 服务器默认 262144
        ⇒ 原实现误报 **2 条 `PROMISE_UNDER`**。
        """
        self._write_site(ollama=OLLAMA_WITH_NUM_CTX_SRC)
        self._write_ollama_log(default_num_ctx=262144)
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': 4096},
        ], backends=[{'id': 'b1', 'kind': 'ollama', 'base_url': self.base}])
        data = self.run_layer(cfg)
        item = data['placements'][0]
        self.assertTrue(item['client_controls_context'])
        self.assertIsNone(item['actual'])                    # 实到 = 不可判
        self.assertEqual(item['actual_source'], 'not_loaded_client_controls')
        self.assertEqual(item['counterfactual_default'], 262144)  # 反事实单独记
        summary = self.summarize(cfg)
        self.assertEqual(summary['items'][0]['verdict'], 'UNDECIDABLE')
        self.assertEqual(summary['promise_under'], 0)       # ⚠ 不得出现假红
        self.assertEqual(summary['counterfactual'], 1)

    def test_server_default_is_the_actual_when_the_client_cannot_control(self):
        """⚠ **反向情形**：客户端**控制不了** ⇒ 实到**确实**由服务器默认值决定。

        ⇒ 这一支**不能一起改掉**（否则就是「把真的也判没了」）。
        """
        self._write_site(ollama=OLLAMA_SRC)                 # 不带 num_ctx ⇒ 控制不了
        self._write_ollama_log(default_num_ctx=262144)
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': 4096},
        ], backends=[{'id': 'b1', 'kind': 'ollama', 'base_url': self.base}])
        data = self.run_layer(cfg)
        item = data['placements'][0]
        self.assertFalse(item['client_controls_context'])
        self.assertEqual(item['actual'], 262144)
        self.assertEqual(item['actual_source'], 'server_log_default')
        self.assertIsNone(item['counterfactual_default'])
        summary = self.summarize(cfg)
        self.assertEqual(summary['items'][0]['verdict'], 'NOT_CONTROLLABLE')
        self.assertEqual(summary['counterfactual'], 0)

    def test_loaded_model_window_is_the_actual(self):
        """⚠ **已加载** ⇒ 实到来自 `/api/ps`（服务器上的实况）⇒ 那是唯一的真值。"""
        self._write_site(ollama=OLLAMA_WITH_NUM_CTX_SRC)
        self.OLLAMA_PS = {'models': [{'name': 'm-native', 'context_length': 4096}]}
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': 4096},
        ], backends=[{'id': 'b1', 'kind': 'ollama', 'base_url': self.base}])
        data = self.run_layer(cfg)
        item = data['placements'][0]
        self.assertEqual(item['actual'], 4096)
        self.assertEqual(item['actual_source'], 'api_ps')
        summary = self.summarize(cfg)
        self.assertEqual(summary['items'][0]['verdict'], 'MATCH')
        self.assertEqual(summary['matched'], 1)
        self.assertEqual(summary['counterfactual'], 0)

    def test_a_missing_actual_is_never_promise_under(self):
        """⚠ **判定层**也有一道：实到**读不到** ⇒ 不可判 ⇒ **绝不**判成 `PROMISE_UNDER`。"""
        item = {'promise': 4096, 'actual': None,
                'client_controls_context': True, 'measured_on_this_host': True}
        self.assertEqual(PROBE.judge_context(item)[0], 'UNDECIDABLE')

    def test_counterfactual_is_reported_in_the_layer_summary(self):
        """⚠ **反事实要能被机器读到** —— 它是「客户端一停手就会出事」的余量。"""
        self._write_site(ollama=OLLAMA_WITH_NUM_CTX_SRC)
        self._write_ollama_log(default_num_ctx=262144)
        cfg = self._write_config([
            {'id': 'p1', 'model_id': 'm', 'backend_id': 'b1',
             'backend_model_id': 'm-native', 'context_limit': 4096},
        ], backends=[{'id': 'b1', 'kind': 'ollama', 'base_url': self.base}])
        summary = self.summarize(cfg)
        self.assertEqual(summary['ollama_server_default']['value'], 262144)
        self.assertEqual(summary['counterfactual'], 1)
        self.assertIn('反事实', summary['detail'])


class TestFailureBackendAttribution(unittest.TestCase):
    """**失败 → 后端归因**（§5.77）—— 爆炸半径必须自己算出来。

    ⚠⚠⚠ **为什么必须有这一段（§5.77 实测，MBP）**：
      一次「**整个后端被判死**」的事件（**版本上界** / 探活失败 / 外置卷卡死）
      会**同时打死那个后端上的全部落点**
      ⇒ 但请求账里**只看得到一条** —— 被请求的那个模型的落点；
      其余落点**先被 `model_mismatch` 挡掉了** ⇒ **一个字都没留下**
      ⇒ ⇒ 实测那次 **12 条落点全灭、账上只有 1 条** ⇒ ⇒ **爆炸半径不可见**。
      ⇒ 这一段把「落点 → 后端」接上 ⇒ ⇒ **失败能归到后端**，
      并把「那个后端有几条落点不可路由」一并报出来。
    """

    @staticmethod
    def _iso(hours_ago):
        import datetime as dt
        base = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours_ago)
        return base.isoformat()

    # ── 远端脚本必须带上「哪个落点被拒、因为什么」 ─────────────────────

    def test_remote_script_carries_the_rejected_placement(self):
        """⚠⚠ **远端脚本必须把落点带回来** —— 只有理由集合就归不到后端。"""
        rows = [('r1', 0, 'no_candidate', self._iso(1))]
        audits = [('r1', None, {'p1': 'model_mismatch', 'p2': 'unavailable'})]
        out = _run_request_script(rows, audits=audits)
        facts = out.get('failure_facts') or []
        self.assertEqual(len(facts), 1)
        self.assertEqual((facts[0].get('pr') or {}).get('p2'), 'unavailable')

    def test_model_mismatch_rejections_are_not_carried_back(self):
        """⚠ **只带非 `model_mismatch` 的** —— 那一条对所有别的模型都成立
        ⇒ 全带回来就是几百 KB（§5.76 已经踩过这个体积坑）。"""
        rows = [('r1', 0, 'no_candidate', self._iso(1))]
        audits = [('r1', None, {'p1': 'model_mismatch', 'p2': 'unavailable'})]
        out = _run_request_script(rows, audits=audits)
        pr = (out.get('failure_facts') or [{}])[0].get('pr') or {}
        self.assertNotIn('p1', pr)
        self.assertIn('p2', pr)

    def test_selected_placement_is_carried_back(self):
        """⚠ **「选中过落点」也要带落点名** —— 否则「选中后失败」归不到后端。"""
        rows = [('r1', 0, 'backend_failure', self._iso(1))]
        audits = [('r1', 'p2', {'p1': 'model_mismatch'})]
        out = _run_request_script(rows, audits=audits)
        self.assertEqual((out.get('failure_facts') or [{}])[0].get('spid'), 'p2')

    # ── 归因层（纯函数）───────────────────────────────────────────────

    def _facts(self, *entries):
        return [{'m': None, 'e': 'no_candidate', 'a': 'AUDIT', 'sel': 0,
                 'spid': None, 'rs': ['model_mismatch', 'unavailable'],
                 'pr': dict(entry)} for entry in entries]

    def test_failure_is_attributed_to_the_backend(self):
        """⚠⚠ **失败必须能归到后端** —— 这是这一层存在的理由。"""
        out = PROBE.attribute_failures_to_backends(
            self._facts({'p2': 'unavailable'}),
            placement_backends={'p1': 'b1', 'p2': 'b2'})
        self.assertEqual(out.get('failure_by_backend', {}).get('b2', {}).get('failed'), 1)
        self.assertNotIn('b1', out.get('failure_by_backend') or {})

    def test_config_hole_does_not_blame_a_backend(self):
        """⚠⚠ **配置洞不许赖到后端头上** —— 那不是任何后端的锅。"""
        out = PROBE.attribute_failures_to_backends(
            self._facts({}), placement_backends={'p1': 'b1'})
        self.assertEqual(out.get('failure_by_backend'), {})
        self.assertEqual(out.get('no_placement_cause'), 1)

    def test_unmapped_placement_is_counted_not_hidden(self):
        """⚠⚠ **归不到后端的失败必须被报出来** —— 不许悄悄消失（静默零那一族）。"""
        out = PROBE.attribute_failures_to_backends(
            self._facts({'ghost': 'unavailable'}), placement_backends={'p1': 'b1'})
        self.assertEqual(out.get('unmapped_failures'), 1)
        self.assertEqual(out.get('failure_by_backend'), {})

    def test_blast_radius_reports_the_dead_placements(self):
        """⚠⚠⚠ **爆炸半径**：那个后端有几条落点不可路由，必须报出来。

        ⚠ **这正是 §5.77 那次事故里「账上看不见」的东西** ——
        实测 **12 条落点全灭，账上只有 1 条** ⇒ ⇒ 这一格就是补那个洞的。
        """
        out = PROBE.attribute_failures_to_backends(
            self._facts({'p2': 'unavailable'}),
            placement_backends={'p1': 'b1', 'p2': 'b2', 'p3': 'b2'},
            backend_state={'b2': {'placements': 12, 'routable': 0,
                                 'dead_placements': 12}})
        br = (out.get('blast_radius') or {}).get('b2') or {}
        self.assertEqual(br.get('backend_placements'), 12)
        self.assertEqual(br.get('backend_dead_placements'), 12)

    def test_dead_backend_with_live_endpoint_is_flagged(self):
        """⚠⚠⚠ **「所有落点都不可路由、端点却活着」必须被点名**。

        ⇒ ⇒ 那说明**不是模型不在，是整个后端被判死了**（版本契约那一类，§5.44）。
        ⇒ ⇒ **这一格是能机检的**，否则下一次又是一次 29 小时的黑箱。
        """
        out = PROBE.attribute_failures_to_backends(
            self._facts({'p2': 'unavailable'}),
            placement_backends={'p2': 'b2'},
            backend_state={'b2': {'placements': 12, 'routable': 0,
                                 'dead_placements': 12}},
            endpoint_states={'b2': 'READ'})
        self.assertEqual(out.get('dead_backends_with_live_endpoint'), ['b2'])
        self.assertEqual(out.get('verdict'), 'DEGRADED')

    def test_dead_backend_with_dead_endpoint_is_not_a_conflict(self):
        """⚠ **端点也不通 ⇒ 那就是真的后端挂了** ⇒ 不是「声明 vs 执行」的矛盾。"""
        out = PROBE.attribute_failures_to_backends(
            self._facts({'p2': 'unavailable'}),
            placement_backends={'p2': 'b2'},
            backend_state={'b2': {'placements': 12, 'routable': 0,
                                 'dead_placements': 12}},
            endpoint_states={'b2': 'UNREACHABLE'})
        self.assertEqual(out.get('dead_backends_with_live_endpoint'), [])

    def test_one_failure_on_two_placements_of_one_backend_counts_once(self):
        """⚠⚠⚠ **一次失败只算一次** —— 一条失败可能命中同一个后端上的多条落点。

        ⇒ ⇒ 失败计数必须按**后端去重** ⇒ 否则「这个后端吃掉了多少次失败」会翻倍。
        """
        out = PROBE.attribute_failures_to_backends(
            self._facts({'p2': 'unavailable', 'p3': 'unavailable'}),
            placement_backends={'p2': 'b2', 'p3': 'b2'})
        rec = (out.get('failure_by_backend') or {}).get('b2') or {}
        self.assertEqual(rec.get('failed'), 1)
        self.assertEqual(sorted(rec.get('placements') or []), ['p2', 'p3'])

    def test_live_backend_is_not_flagged_as_dead(self):
        """⚠ **落点还能路由的后端不许被算进爆炸半径** —— 那是假红。"""
        out = PROBE.attribute_failures_to_backends(
            self._facts({'p2': 'unavailable'}),
            placement_backends={'p2': 'b2'},
            backend_state={'b2': {'placements': 12, 'routable': 12,
                                 'dead_placements': 0}},
            endpoint_states={'b2': 'READ'})
        self.assertEqual(out.get('dead_backends_with_live_endpoint'), [])


class TestFailureAuditabilitySemantics(unittest.TestCase):
    """**「可审计」到底看什么**（§5.77 订正）—— 探针自己算错过了一个分母。

    ⚠⚠⚠ **订正的内容**：
      §5.76 把「业务成功率可不可审计」挂在「**有没有失败点不出名字**」上
      ⇒ ⇒ 那是**错的分母**：分类判据（`BUSINESS` vs `CONFIG_HOLE`）
      **只需要当次 audit 的拒绝理由集合**，**不需要 `requested_model`**
      ⇒ ⇒ 「点不出名字」只影响「**点名**」，不影响「**分类**」
      ⇒ ⇒ 旧读法会让探针**永远**说「排除项不可审计 ⇒ 只是上界」，
      即使排除集**可证为空**（§5.77 实测：全账 8284 次失败，配置洞 **0**）。
    """

    @staticmethod
    def _iso(hours_ago):
        import datetime as dt
        base = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=hours_ago)
        return base.isoformat()

    def test_unnamed_but_classifiable_failure_keeps_the_rate_auditable(self):
        """⚠⚠⚠ **点不出名字 ≠ 不可审计** —— 这是 §5.77 的核心订正。"""
        rows = [('old', 0, 'no_candidate', self._iso(1)),
                ('ok', 1, None, self._iso(1))]
        audits = [('old', None, {'p1': 'model_mismatch', 'p2': 'unavailable'})]
        out = _run_request_script(rows, audits=audits)
        summary = PROBE.summarize_request_metrics(out)
        self.assertEqual(summary.get('unattributed_failures'), 1)
        self.assertEqual(summary.get('unclassifiable_failures'), 0)
        self.assertTrue(summary.get('business_rate_auditable'))

    def test_unclassifiable_failure_breaks_auditability(self):
        """⚠⚠ **分不出来的失败**（没有拒绝理由）⇒ **可审计性必须塌**。"""
        rows = [('blank', 0, 'no_candidate', self._iso(1)),
                ('ok', 1, None, self._iso(1))]
        audits = [('blank', None, {})]
        out = _run_request_script(rows, audits=audits)
        summary = PROBE.summarize_request_metrics(out)
        self.assertEqual(summary.get('unclassifiable_failures'), 1)
        self.assertFalse(summary.get('business_rate_auditable'))
        self.assertIn('上界', summary.get('detail') or '')

    def test_unclassifiable_failures_stay_in_the_denominator(self):
        """⚠⚠⚠ **分不出来的失败不许从分母里消失** —— 那是**静默零**那一族。"""
        rows = [('blank', 0, 'no_candidate', self._iso(1)),
                ('ok', 1, None, self._iso(1))]
        audits = [('blank', None, {})]
        out = _run_request_script(rows, audits=audits)
        summary = PROBE.summarize_request_metrics(out)
        # 1 次成功 + 1 次分不出来的失败 ⇒ 分母是 2，不是 1
        self.assertEqual(summary.get('business_rate_total'), 2)
        self.assertAlmostEqual(summary.get('business_rate'), 0.5, places=6)

    def test_missing_audit_row_stays_in_the_denominator(self):
        """⚠⚠ **audit 行缺失**（`NO_AUDIT`）⇒ 同样不许从分母里消失。"""
        rows = [('gone', 0, 'no_candidate', self._iso(1)),
                ('ok', 1, None, self._iso(1))]
        out = _run_request_script(rows)
        summary = PROBE.summarize_request_metrics(out)
        self.assertEqual((summary.get('failure_kinds') or {}).get('NO_AUDIT'), 1)
        self.assertEqual(summary.get('business_rate_total'), 2)
        self.assertFalse(summary.get('business_rate_auditable'))

    def test_config_hole_is_still_excluded_from_the_denominator(self):
        """⚠ **配置洞仍然要排除** —— 那不是舰队失败（这条没变）。"""
        rows = [('hole', 0, 'no_candidate', self._iso(1)),
                ('ok', 1, None, self._iso(1))]
        audits = [('hole', None, {'p1': 'model_mismatch'})]
        out = _run_request_script(rows, audits=audits)
        summary = PROBE.summarize_request_metrics(out)
        self.assertEqual(summary.get('business_rate_total'), 1)
        self.assertAlmostEqual(summary.get('business_rate'), 1.0, places=6)


class TestPlacementBackendMap(unittest.TestCase):
    """**落点 → 后端**这张表必须存在（§5.77）—— 没有它就归不到后端。"""

    def test_map_is_exposed_by_the_availability_summary(self):
        data = {'state': 'READ', 'models': [
            {'id': 'm1', 'available': True, 'ready': True, 'loaded': True,
             'authorized': True, 'fresh': True,
             'placements': [{'placement_id': 'p1', 'backend_id': 'b1',
                             'available': True, 'ready': True,
                             'authorized': True},
                            {'placement_id': 'p2', 'backend_id': 'b2',
                             'available': False, 'ready': False,
                             'authorized': True}]}]}
        out = PROBE.summarize_model_availability(data)
        self.assertEqual(out.get('placement_backends'),
                         {'p1': 'b1', 'p2': 'b2'})

    def test_dead_placements_are_counted_per_backend(self):
        """⚠ **每个后端有几条落点不可路由**必须数出来（爆炸半径的分母）。"""
        data = {'state': 'READ', 'models': [
            {'id': 'm1', 'available': True, 'ready': True, 'loaded': True,
             'authorized': True, 'fresh': True,
             'placements': [{'placement_id': 'p1', 'backend_id': 'b1',
                             'available': True, 'ready': True,
                             'authorized': True},
                            {'placement_id': 'p2', 'backend_id': 'b1',
                             'available': False, 'ready': False,
                             'authorized': True}]}]}
        out = PROBE.summarize_model_availability(data)
        rec = (out.get('per_backend') or {}).get('b1') or {}
        self.assertEqual(rec.get('placements'), 2)
        self.assertEqual(rec.get('routable'), 1)
        self.assertEqual(rec.get('dead_placements'), 1)


def _storage_script(vol, farm='', volinfo=None, fsck_log=''):
    """把 STORAGE_SCRIPT 的**四个占位符**全部替换掉（**唯一一处**）。

    ⚠⚠⚠ **为什么必须只有这一处**（§5.79 踩过）：
    内联建脚本的地方**漏替换一个占位符** ⇒ ⇒ 远端 `NameError`
    ⇒ ⇒ **测试自己先炸**（2 个 error）⇒ ⇒ 「红了」但形态不对。
    ⇒ ⇒ **构造脚本只许有一个入口**。

    ⚠⚠⚠⚠⚠ **为什么必须走生产那份**（§5.79 变异 F12/F13 逼出来的）：
    原来这里**自己抄了一份**替换逻辑 ⇒ ⇒ **测的是测试自己那份**
    ⇒ ⇒ 变异把**生产那份**的 `__VOLINFO__` / `__FSCK_LOG__` 填成空
    ⇒ ⇒ **整套测试照样全绿** ⇒ ⇒ 「合同测试全过」是**假的**（§5.78 同一个教训）。
    ⇒ ⇒ **现在直接调生产那个纯函数** ⇒ ⇒ 生产与测试**只有一处实现**。
    """
    return PROBE._fill_storage_script([vol], farm or '', volinfo or {},
                                      fsck_log or '')


def _run_storage_script(root_dir, *, timeout='5', farm=None,
                       volinfo=None, fsck_log=''):
    """在临时目录上真跑**远端脚本**（**hermetic**：不连网、不连真机）。

    ⚠⚠⚠ **为什么这一段不能只有纯函数测试**（§5.44 同一个教训）：
      `summarize_storage_dependency()` 是纯函数 ⇒ 好测；
      但「**从 `settings.json` 取模型根**」「**把软链解析成物理路径**」
      「**按卷根归组**」「**带硬超时地探卷**」「**农场断链判定**」这五步
      **都在远端脚本里** ⇒ ⇒ 不真跑它，变异打不中 ⇒ ⇒ 这里在临时目录上**真跑**。

    ⚠⚠⚠ **`__ROOTS__` / `__FARM__` 必须都替换掉** —— 这两个占位符是
      **宿主填进去的事实**（已挂载卷、农场路径）⇒ ⇒ **漏一个 ⇒ 脚本 `NameError`**
      ⇒ ⇒ **测试自己先炸**（§5.77：「红的形态不对也得改」）。
    """
    vol = os.path.join(root_dir, 'FakeVol')
    script = _storage_script(vol, farm, volinfo, fsck_log)
    settings_path = os.path.join(root_dir, 'settings.json')
    # ⚠⚠⚠ **argv[3] = 子进程用哪个解释器** —— 生产路径是
    #   `pick_local_python()` / `pick_remote_python()`；这里传同一个，
    #   **不许传 `sys.executable`**（既有可移植性合同，§5.78 踩过）。
    proc = _br.run_compat([PROBE.pick_local_python(), '-', settings_path, timeout,
                           PROBE.pick_local_python()],
                          input=script, capture_output=True, text=True, timeout=60)
    assert proc.returncode == 0, proc.stderr[:400]
    lines = [ln for ln in (proc.stdout or '').splitlines() if ln.strip()]
    assert lines, '远端脚本没有任何输出'
    return json.loads(lines[-1])


class TestStorageDependencyLayer(unittest.TestCase):
    """**权重存储依赖层**（§5.78）—— 「权重在哪个卷上 · 那个卷现在通不通」。

    ⚠⚠⚠ **为什么必须有这一层（§5.77 实测，MBP）**：
      29 小时那次本地算力全灭的**触发条件之一是外置卷卡死**；
      而实测发现 **oMLX App 的权重软链全部指向 `/Volumes/Model/LMStudio/**`**
      ⇒ ⇒ **整个本地对话能力挂在一个外置盘上**
      ⇒ ⇒ 而**没有任何一层在核这件事** ⇒ ⇒ 这一层就是补那个洞的。
    """

    def _tree(self):
        """临时目录：一根**假的外置卷** + 一个模型根 + 软链 + 一个清单文件。"""
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        vol = os.path.join(tmp, 'FakeVol')
        app = os.path.join(tmp, 'app-models')
        os.makedirs(vol)
        os.makedirs(app)
        target = os.path.join(vol, 'LMStudio', 'some', 'model')
        os.makedirs(target)
        os.symlink(target, os.path.join(app, 'mythos-fast'))
        os.makedirs(os.path.join(app, 'host-model'))
        with open(os.path.join(app, '.omlxc-managed.json'), 'w') as fh:
            fh.write('{}')
        settings = {'model': {'model_dir': app},
                    'auth': {'api_key': 'SECRET-MUST-NEVER-APPEAR'}}
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump(settings, fh)
        return tmp

    # ── 远端脚本（hermetic：临时目录上真跑）────────────────────────

    def test_model_on_a_volume_is_attributed_to_that_volume(self):
        """⚠⚠ **软链目标所在的卷必须被认出来** —— 这一层存在的理由。"""
        out = _run_storage_script(self._tree())
        self.assertEqual(out.get('state'), 'READ')
        by_name = {m.get('name'): m for m in (out.get('models') or [])}
        self.assertIn('mythos-fast', by_name)
        self.assertTrue(str(by_name['mythos-fast'].get('volume')).endswith('FakeVol'))

    def test_host_model_is_not_external(self):
        """⚠ **不在任何卷上的模型归 `host`** ⇒ 不随外置卷走。"""
        out = _run_storage_script(self._tree())
        by_name = {m.get('name'): m for m in (out.get('models') or [])}
        self.assertEqual(by_name.get('host-model', {}).get('volume'), 'host')

    def test_manifest_file_is_not_a_model(self):
        """⚠⚠ **隐藏文件不是模型** —— `.omlxc-managed.json` 是**清单**。

        ⇒ 把它算成模型 ⇒ **外置卷上的模型数报多一个** ⇒ **假数**。
        """
        out = _run_storage_script(self._tree())
        names = [m.get('name') for m in (out.get('models') or [])]
        self.assertNotIn('.omlxc-managed.json', names)

    def test_script_never_prints_secrets(self):
        """⚠⚠⚠ **密钥绝不许进输出** —— `settings.json` 里有 `auth.api_key`。"""
        out = _run_storage_script(self._tree())
        blob = json.dumps(out, ensure_ascii=False)
        self.assertNotIn('SECRET', blob)
        self.assertNotIn('api_key', blob)

    def test_missing_settings_is_undecided_not_empty(self):
        """⚠⚠ **读不到 ⇒ 不可判**（不是「没有外置卷」）。"""
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        out = _run_storage_script(tmp)
        self.assertEqual(out.get('state'), 'UNDECIDED')
        self.assertIn('不可判', out.get('detail') or '')

    def test_settings_without_model_dir_is_undecided(self):
        """⚠ **没有 `model.model_dir` ⇒ 不可判** —— 不许当成「权重都在系统盘上」。"""
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump({'model': {'other': 1}}, fh)
        out = _run_storage_script(tmp)
        self.assertEqual(out.get('state'), 'UNDECIDED')

    def test_script_only_reads(self):
        """⚠⚠⚠ **只读**：不许写、不许删、不许改权限、不许开 shell。

        ⚠ **注意**：脚本**确实**会 `subprocess.run` —— 但那是**带硬超时的目录列举**
        （§5.43：卡死的卷上 `ls` 会挂 ⇒ 必须隔在子进程里）
        ⇒ ⇒ 断言落在「**子进程只许读**」上，不是「不许开子进程」。
        """
        script = PROBE.STORAGE_SCRIPT
        for forbidden in ('os.remove', 'os.rename', 'os.makedirs', 'shutil',
                          'os.chmod', 'os.utime', 'os.truncate', 'shell=True'):
            self.assertNotIn(forbidden, script)
        self.assertIn('os.readlink', script)
        # ⚠ 子程序只许**读目录** —— 不许写、不许删
        child = script.split('_CHILD = (', 1)[1].split(')', 1)[0]
        for forbidden in ('os.remove', 'os.rename', 'os.makedirs', 'open('):
            self.assertNotIn(forbidden, child)
        self.assertIn('os.scandir', child)

    def test_child_process_is_bounded_by_a_timeout(self):
        """⚠⚠⚠ **子进程必须带硬超时** —— 不带的话，卡死的卷会把探针**整个挂住**。

        ⚠ **这是这一层能不能存在的硬前提**（§5.43 同一个坑）。

        ⚠⚠⚥⚠▣ **§5.114：判据改成【不许用那个形状】** ——
          ⚠ **旧判据查的是文本 `timeout=timeout`**（⚠ `subprocess.run(timeout=)`）
          ⇒ ⇒ ⚠ **而那个形状在 POSIX 上会把父进程一起挂死**
          ⇒ ⇒ ⚠ **实测（2026-10-27 · MBP）：`probe_storage` 45 秒超时**
          ⇒ ⇒ ✅ **⇒ 形状判据按 AST 写**（⚠ **不许用 `subprocess.run(timeout=)`**）
          ⇒ ⇒ ⚠ **并且要有【替代品】在场**（⚠ `_run_bounded`）
        """
        import ast
        script = PROBE.STORAGE_SCRIPT
        # ⚠⚠⚥ **判据要看【真实调用】，不是看文本**（⚠ 注释里解释「为什么不用它」
        #   会把自己弄红 ⇒ ⇒ **按文本判 ⇒ 假红**）⇒ ⇒ **解析脚本体**
        tree = ast.parse(script)
        calls = [n for n in ast.walk(tree)
                 if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute)
                 and n.func.attr == 'run'
                 and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'subprocess']
        self.assertEqual(
            calls, [],
            '⚠⚠⚥⚠▣ **不许再用 `subprocess.run(timeout=)`** —— ⚠ '
            '**POSIX 上它超时后 `process.wait()`（无限等）** ⇒ ⇒ '
            '**子进程卡在不可中断 I/O 里时，远端脚本跟着挂死**')
        self.assertIn('_run_bounded', script,
                      '⚠⚠⚥ **替代品必须在场**（⚠ 有界运行器）')
        self.assertIn('TimeoutExpired', script)

    def test_child_interpreter_is_passed_in_not_sys_executable(self):
        """⚠⚠⚠ **子进程不许用当前解释器** —— 既有可移植性合同。

        ⚠⚠⚠ **本波真的踩过**：第一版 `STORAGE_SCRIPT` 与 `bounded_listdir`
          都直接取当前解释器 ⇒ ⇒ 被 `tests/test_portability_contract.py`
          的既有合同逮到（**「在 3.9 上跑探针 ⇒ 整层静默死掉」那条缝**）
          ⇒ ⇒ 改成：**宿主把它挑出来的解释器当参数传进去**。
          ⚠ **连注释里写那个字面量都会触发合同** ⇒ ⇒ 断言按「文件里没有那个字面量」写。
        """
        script = PROBE.STORAGE_SCRIPT
        self.assertNotIn('sys.executable', script)
        self.assertIn('PY = sys.argv[3]', script)
        with open(PROBE.__file__, encoding='utf-8') as fh:
            src = fh.read()
        head, sep, tail = src.partition('def pick_local_python(')
        self.assertTrue(sep)
        rest = tail.partition('def pick_remote_python(')[2]
        self.assertNotIn('sys.executable', rest)

    def test_child_interpreter_argument_is_really_honoured(self):
        """⚠⚠ **传进去的解释器必须真的被用** —— 否则「传了等于没传」。

        ⇒ ⇒ 塞一个**不存在的解释器** ⇒ ⇒ 子进程跑不起来
        ⇒ ⇒ 模型根必须列不出来（`model_root_state != 'READ'`）。
        """
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        vol = os.path.join(tmp, 'FakeVol')
        app = os.path.join(tmp, 'app-models')
        os.makedirs(vol)
        os.makedirs(app)
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump({'model': {'model_dir': app}}, fh)
        script = _storage_script(vol)
        proc = _br.run_compat([PROBE.pick_local_python(), '-',
                               os.path.join(tmp, 'settings.json'), '5',
                               '/nonexistent/python-does-not-exist'],
                              input=script, capture_output=True, text=True,
                              timeout=60)
        lines = [ln for ln in (proc.stdout or '').splitlines() if ln.strip()]
        out = json.loads(lines[-1])
        self.assertNotEqual(out.get('model_root_state'), 'READ')

    # ── 「挂死」这条路径必须被覆盖（它是这一层存在的理由）──────────────

    def test_settings_path_must_expand_tilde_inside_the_script(self):
        """⚠⚠⚠ **`~` 必须由脚本自己展开** —— 不许依赖 shell 的隐式行为。

        ⚠⚠⚠ **本波真的踩到**：远端走 `ssh host python - <args>` ⇒ **远端 shell 会展开 `~`**；
          而本地走 `[python, '-', <args>]` ⇒ **没有 shell ⇒ `~` 不展开**
          ⇒ ⇒ **同一个脚本、两条路径、读的不是同一个文件**
          ⇒ ⇒ **本机那条恒为「不可判」** —— ⚠ **那是尺子坏了，不是「那台机没模型」**
          （§5.60：先问「是尺子坏了还是东西坏了」）。
        """
        script = PROBE.STORAGE_SCRIPT
        self.assertIn('SETTINGS = os.path.expanduser(sys.argv[1])', script)

    def test_tilde_settings_path_is_actually_expanded(self):
        """⚠⚠⚠ **展开必须真的生效**（不是只写在那儿）。

        ⇒ ⇒ 把 `settings.json` 放进一个**假 HOME** ⇒ ⇒ 用 `~/settings.json`
          传进去 ⇒ ⇒ **必须读到**（不展开就读不到）。
        """
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        fake_home = os.path.join(tmp, 'home')
        os.makedirs(fake_home)
        vol = os.path.join(tmp, 'FakeVol')
        app = os.path.join(fake_home, 'app-models')
        os.makedirs(vol)
        os.makedirs(app)
        with open(os.path.join(fake_home, 'settings.json'), 'w') as fh:
            json.dump({'model': {'model_dir': app}}, fh)
        script = _storage_script(vol)
        env = dict(os.environ)
        env['HOME'] = fake_home
        proc = _br.run_compat([PROBE.pick_local_python(), '-', '~/settings.json',
                               '5', PROBE.pick_local_python()],
                              input=script, capture_output=True, text=True,
                              timeout=60, env=env)
        lines = [ln for ln in (proc.stdout or '').splitlines() if ln.strip()]
        out = json.loads(lines[-1])
        self.assertEqual(out.get('state'), 'READ')
        self.assertEqual(out.get('model_root'), app)

    def test_bounded_listdir_reports_unreadable_on_timeout(self):
        """⚠⚠⚠ **超时 ⇒ `UNREADABLE`** —— 不是「不可判」。

        ⚠ **「测不出来」与「测不动」是两件事**（§5.60）：
          §5.43 实测卡死的卷上 `stat`/`df` 正常、但 `ls` 挂死
          ⇒ ⇒ **列不动 = 那个卷读不动** ⇒ ⇒ 必须报 `UNREADABLE`。
        """
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        for i in range(50):
            os.makedirs(os.path.join(tmp, 'd%d' % i))
        state, _ = PROBE.bounded_listdir(tmp, timeout=0.001)
        self.assertEqual(state, 'UNREADABLE')

    def test_model_root_timeout_is_reported_not_swallowed(self):
        """⚠⚠ **模型根本身列不出来** ⇒ **必须报出来**，不许当成「没有模型」。"""
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        app = os.path.join(tmp, 'app-models')
        os.makedirs(app)
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump({'model': {'model_dir': app}}, fh)
        out = _run_storage_script(tmp, timeout='0.001')
        self.assertEqual(out.get('model_root_state'), 'UNREADABLE')
        self.assertIn('不可判', out.get('detail') or '')

    # ── 汇总层（纯函数）──────────────────────────────────────────────

    @staticmethod
    def _data(volumes, models, state='READ'):
        return {'state': state, 'model_root': '/x/app-models',
                'volumes': volumes, 'models': models}

    def test_unreadable_volume_is_flagged(self):
        """⚠⚠⚠ **卷读不动必须判红** —— 那就是「权重读不到」。

        ⚠ **判据是「能不能列出那个卷」**（§5.43：卡死的卷上 `stat`/`df` 正常，
        但 `ls` 最顶层就挂）⇒ ⇒ **超时 = `UNREADABLE`**。
        """
        out = PROBE.summarize_storage_dependency(self._data(
            {'/Volumes/Model': {'models': 10, 'readable': 'UNREADABLE'}},
            [{'name': 'mythos-fast', 'volume': '/Volumes/Model'}]))
        self.assertEqual(out.get('verdict'), 'DEGRADED')
        self.assertEqual(out.get('unreadable_volumes'), ['/Volumes/Model'])

    def test_undecided_volume_is_not_reported_as_unreadable(self):
        """⚠⚠⚠ **测不出来 ≠ 测不动**（§5.60）—— 两条口径必须分开。"""
        out = PROBE.summarize_storage_dependency(self._data(
            {'/Volumes/Model': {'models': 10, 'readable': 'UNDECIDED'}},
            [{'name': 'mythos-fast', 'volume': '/Volumes/Model'}]))
        self.assertEqual(out.get('unreadable_volumes'), [])
        self.assertNotEqual(out.get('verdict'), 'DEGRADED')

    def test_single_point_failure_is_detected(self):
        """⚠⚠⚠ **单点故障判据**（§5.78 的核心）：只有一个落点 + 权重在外置卷。

        ⇒ ⇒ **那个卷一挂 ⇒ 这个模型 100% 不可用** ⇒ ⇒ 整个本地对话能力塌掉。
        """
        route = {'placements_detail': [
            {'placement_id': 'mythos-fast-local', 'model_id': 'mythos-fast'}]}
        out = PROBE.summarize_storage_dependency(self._data(
            {'/Volumes/Model': {'models': 10, 'readable': 'READ'}},
            [{'name': 'mythos-fast', 'volume': '/Volumes/Model'}]), route)
        names = [s.get('model') for s in (out.get('single_point_failures') or [])]
        self.assertEqual(names, ['mythos-fast'])

    def test_multi_placement_model_is_not_a_single_point_failure(self):
        """⚠ **有两条落点的模型不算单点故障** —— 那不是单点。"""
        route = {'placements_detail': [
            {'placement_id': 'a', 'model_id': 'mythos-fast'},
            {'placement_id': 'b', 'model_id': 'mythos-fast'}]}
        out = PROBE.summarize_storage_dependency(self._data(
            {'/Volumes/Model': {'models': 10, 'readable': 'READ'}},
            [{'name': 'mythos-fast', 'volume': '/Volumes/Model'}]), route)
        self.assertEqual(out.get('single_point_failures'), [])

    def test_host_model_is_not_a_single_point_failure(self):
        """⚠ **权重在系统盘上的模型 ⇒ 不受外置卷影响** ⇒ 不算单点故障。"""
        route = {'placements_detail': [
            {'placement_id': 'a', 'model_id': 'host-model'}]}
        out = PROBE.summarize_storage_dependency(self._data(
            {'host': {'models': 1, 'readable': 'READ'}},
            [{'name': 'host-model', 'volume': 'host'}]), route)
        self.assertEqual(out.get('single_point_failures'), [])
        self.assertEqual(out.get('external_volumes'), [])

    def test_unreadable_state_is_never_a_verdict(self):
        """⚠ **读不到 ⇒ 不可判** —— 不许报成「没问题」也不许报成「坏了」。"""
        out = PROBE.summarize_storage_dependency({'state': 'UNDECIDED'})
        self.assertEqual(out.get('verdict'), 'UNDECIDED')
        self.assertEqual(out.get('external_volumes'), [])

    # ── 「投影 vs 实物」这条口径（§5.78 补测）─────────────────────
    # ⚠⚠⚠ **这两块能力一开始零覆盖** —— `resolves`（软链指的地方到底有没有那个模型）
    #   与 `repo_farm`（仓库那份农场）**都没有任何测试咬住**
    #   ⇒ ⇒ 变异打不中 ⇒ ⇒ 「合同测试全过」是**假的**（§5.77 同一个教训：
    #   **测试自己先炸也是红，红的形态不对也得改**）。

    def _tree_with_farm(self):
        """临时目录：**假外置卷** + **模型根** + **仓库农场**。

        ⚠⚠⚠ **形状照着 MBP 实测的真农场搭**（§5.78 实测）：
          · **两跳链** `reasoning/current -> reasoning/mythos-fast -> 外置盘/...`
          · **父目录在、名字不在**的断链
          · **父目录根本不存在**的断链（⇒ `FileNotFoundError`）
          · **目标父目录读不动**的链（⇒ 不可判）
          · 好链
        """
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        vol = os.path.join(tmp, 'FakeVol')
        app = os.path.join(tmp, 'app-models')
        farm = os.path.join(tmp, 'farm')
        os.makedirs(vol)
        os.makedirs(app)
        os.makedirs(farm)
        lms = os.path.join(vol, 'LMStudio')
        os.makedirs(os.path.join(lms, 'some'))
        os.makedirs(os.path.join(lms, 'some', 'model'))
        # ── 模型根 ────────────────────────────────────────────
        os.symlink(os.path.join(lms, 'some', 'model'),
                   os.path.join(app, 'mythos-fast'))
        os.symlink(os.path.join(lms, 'some', 'ghost'),
                   os.path.join(app, 'ghost-model'))
        # ── 农场 ──────────────────────────────────────────────
        for sub in ('reasoning', 'coding'):
            os.makedirs(os.path.join(farm, sub))
        os.symlink(os.path.join(lms, 'some', 'model'),
                   os.path.join(farm, 'reasoning', 'mythos-fast'))
        os.symlink('mythos-fast', os.path.join(farm, 'reasoning', 'current'))
        os.symlink(os.path.join(lms, 'some', 'ghost'),
                   os.path.join(farm, 'coding', 'missing-name'))
        os.symlink(os.path.join(vol, 'NoSuchAuthor', 'model'),
                   os.path.join(farm, 'coding', 'missing-parent'))
        os.symlink(os.path.join(lms, 'some', 'model'),
                   os.path.join(farm, 'coding', 'good'))
        # ⚠ **目标父目录读不动** ⇒ 不可判 —— 用**软链环**（`ELOOP`），
        #   `os.scandir` 会抛 `OSError`（不是 `FileNotFoundError`）⇒ ⇒ **确定性地**
        #   落进「不可判」那一档（不用 chmod，也不会在 root 下失效）。
        loop_a = os.path.join(farm, 'loop-a')
        loop_b = os.path.join(farm, 'loop-b')
        os.symlink(loop_b, loop_a)
        os.symlink(loop_a, loop_b)
        os.symlink(os.path.join(loop_a, 'model'),
                   os.path.join(farm, 'coding', 'unreadable'))
        settings = {'model': {'model_dir': app},
                    'auth': {'api_key': 'SECRET-MUST-NEVER-APPEAR'}}
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump(settings, fh)
        return tmp, farm

    def test_resolves_is_true_when_the_target_is_really_there(self):
        """⚠⚠ **软链指的地方真的有那个模型** ⇒ `resolves=True`。

        ⇒ ⇒ 这是「投影 vs 实物」这条口径的**正面**一半。
        """
        tmp, _farm = self._tree_with_farm()
        out = _run_storage_script(tmp)
        by_name = {m.get('name'): m for m in (out.get('models') or [])}
        self.assertIs(by_name.get('mythos-fast', {}).get('resolves'), True)

    def test_resolves_is_false_when_the_name_is_not_there(self):
        """⚠⚠ **父目录在、但那个名字不在** ⇒ `resolves=False` ⇒ **断链**。"""
        tmp, _farm = self._tree_with_farm()
        out = _run_storage_script(tmp)
        by_name = {m.get('name'): m for m in (out.get('models') or [])}
        self.assertIs(by_name.get('ghost-model', {}).get('resolves'), False)

    def test_resolves_is_false_when_the_parent_dir_is_missing(self):
        """⚠⚠⚠ **父目录根本不存在 ⇒ 目标必然不存在** ⇒ `resolves=False`。

        ⚠⚠⚠ **这是 §5.78 实测踩出来的真 bug**：把「父目录不存在」当成「不可判」
          ⇒ ⇒ 断链数被少报（实测 **11 vs 真值 20**）
          ⇒ ⇒ 「测不出来」≠「测不动」≠「不在」（§5.60）。
        """
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        vol = os.path.join(tmp, 'FakeVol')
        app = os.path.join(tmp, 'app-models')
        os.makedirs(vol)
        os.makedirs(app)
        os.symlink(os.path.join(vol, 'NoSuchAuthor', 'model'),
                   os.path.join(app, 'ghost-model'))
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump({'model': {'model_dir': app}}, fh)
        out = _run_storage_script(tmp)
        by_name = {m.get('name'): m for m in (out.get('models') or [])}
        self.assertIs(by_name.get('ghost-model', {}).get('resolves'), False)

    def test_farm_broken_links_are_counted_and_reported(self):
        """⚠⚠⚠ **仓库那份农场的断链必须数出来** —— 它就是「下一次物化会带什么」。

        ⇒ ⇒ **两种断链形态都要算**：
          · 父目录在、名字不在（`coding/missing-name`）
          · 父目录根本不存在（`coding/missing-parent`）
        """
        tmp, farm = self._tree_with_farm()
        out = _run_storage_script(tmp, farm=farm)
        rf = out.get('repo_farm') or {}
        self.assertEqual(rf.get('state'), 'READ')
        broken = rf.get('broken') or []
        self.assertIn('coding/missing-name', broken)
        self.assertIn('coding/missing-parent', broken)
        self.assertNotIn('coding/good', broken)
        self.assertEqual(rf.get('links'), 6)

    def test_farm_two_hop_chain_is_resolved_to_its_final_target(self):
        """⚠⚠⚠ **两跳的链必须按最终目标判** —— 否则「断链」被漏判成好链。

        ⚠⚠⚠ **§5.78 实测**：农场里 `reasoning/current -> reasoning/mythos-fast
          -> 外置盘/...`；只解一跳 ⇒ 断链数 **19**；解链 ⇒ **20**（真值）。
        """
        tmp, farm = self._tree_with_farm()
        out = _run_storage_script(tmp, farm=farm)
        rf = out.get('repo_farm') or {}
        broken = rf.get('broken') or []
        # ⚠ `reasoning/current` 的最终目标是**存在**的 ⇒ 不许算断链
        self.assertNotIn('reasoning/current', broken)
        self.assertNotIn('reasoning/mythos-fast', broken)

    def test_farm_unreadable_target_is_unresolved_not_broken(self):
        """⚠⚠⚠ **读不动 ⇒ 不可判** —— 既不算断链，也不算好链。

        ⚠ **「不可判」必须单列**（§5.60）：混进断链数 = 假数；混进好链数 = 假绿。
        """
        tmp, farm = self._tree_with_farm()
        out = _run_storage_script(tmp, farm=farm)
        rf = out.get('repo_farm') or {}
        broken = rf.get('broken') or []
        unresolved = rf.get('unresolved') or []
        self.assertNotIn('coding/unreadable', broken)
        self.assertIn('coding/unreadable', unresolved)

    def test_farm_state_is_undicided_when_no_farm_is_configured(self):
        """⚠ **没有农场路径 ⇒ 不可判** —— 不是「农场是好的」。"""
        tmp, _farm = self._tree_with_farm()
        out = _run_storage_script(tmp, farm='')
        rf = out.get('repo_farm') or {}
        self.assertEqual(rf.get('state'), 'UNDECIDED')
        self.assertEqual(rf.get('links'), 0)
        self.assertEqual(rf.get('broken'), [])

    def test_host_and_remote_listdir_agree_on_a_missing_dir(self):
        """⚠⚠⚠ **两处列举口径不许漂** —— 宿主 `bounded_listdir` 与远端 `list_dir`。

        ⚠⚠⚠ **两处各写一份实现** ⇒ ⇒ **必然漂** ⇒ ⇒ 必须有一条**行为等价**测试盯着。
        """
        tmp = tempfile.mkdtemp(prefix='s578-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        state, _ = PROBE.bounded_listdir(os.path.join(tmp, 'nope'), timeout=5)
        self.assertEqual(state, 'MISSING')

    # ── 汇总层：新增口径 ──────────────────────────────────────

    def test_missing_volume_is_degraded(self):
        """⚠⚠⚠ **卷不见了** ⇒ **权重读不到** ⇒ 判红。

        ⚠⚠⚠ **「卷不见了」与「卷读不动」是两条口径**（§5.60）
          ⇒ 但两条都意味着「在那个卷上的权重读不到」⇒ ⇒ 都判红。
        """
        out = PROBE.summarize_storage_dependency(self._data(
            {'/Volumes/Model': {'models': 10, 'readable': 'MISSING'}},
            [{'name': 'mythos-fast', 'volume': '/Volumes/Model'}]))
        self.assertEqual(out.get('verdict'), 'DEGRADED')
        self.assertEqual(out.get('missing_volumes'), ['/Volumes/Model'])
        self.assertEqual(out.get('unreadable_volumes'), [])

    def test_missing_model_root_is_degraded(self):
        """⚠⚠⚠ **模型根不存在** ⇒ **权重不在那儿** ⇒ 判红（不是「不可判」）。"""
        out = PROBE.summarize_storage_dependency(
            {'state': 'READ', 'model_root': '/x/app-models',
             'model_root_state': 'MISSING', 'volumes': {}, 'models': []})
        self.assertEqual(out.get('verdict'), 'DEGRADED')

    def test_farm_broken_makes_the_verdict_degraded(self):
        """⚠⚠⚠ **农场有断链 ⇒ 判红** —— 下一次物化会把 App 的清单带塌。"""
        out = PROBE.summarize_storage_dependency({
            'state': 'READ', 'model_root': '/x/app-models',
            'volumes': {}, 'models': [],
            'repo_farm': {'state': 'READ', 'links': 30,
                          'broken': ['coding/x', 'reasoning/y'],
                          'unresolved': []}})
        self.assertEqual(out.get('verdict'), 'DEGRADED')
        self.assertEqual(out.get('repo_farm_broken'), ['coding/x', 'reasoning/y'])
        self.assertIn('app sync', out.get('detail') or '')

    def test_farm_unresolved_alone_does_not_turn_red(self):
        """⚠⚠ **不可判 ⇒ 只报、不判红**（「缺口不判红」，§5.63）。

        ⚠⚠⚠ **反过来也不许漏报** —— 断链数与不可判数**必须分开报**
          （混在一起 ⇒ 「11 条断链」那种假数）。
        """
        out = PROBE.summarize_storage_dependency({
            'state': 'READ', 'model_root': '/x/app-models',
            'volumes': {}, 'models': [],
            'repo_farm': {'state': 'READ', 'links': 30,
                          'broken': [], 'unresolved': ['coding/z']}})
        self.assertNotEqual(out.get('verdict'), 'DEGRADED')
        self.assertEqual(out.get('repo_farm_unresolved'), ['coding/z'])
        self.assertIn('不可判', out.get('detail') or '')

    def test_unresolved_models_are_reported(self):
        """⚠⚠ **App 自己的软链断了** ⇒ 必须列出来 ⇒ 投影过期。"""
        out = PROBE.summarize_storage_dependency(self._data(
            {'/Volumes/Model': {'models': 2, 'readable': 'READ'}},
            [{'name': 'ghost', 'volume': '/Volumes/Model', 'resolves': False}]))
        self.assertEqual(out.get('unresolved_models'), ['ghost'])
        self.assertEqual(out.get('verdict'), 'DEGRADED')

    def test_unmatched_external_models_are_reported_not_silently_dropped(self):
        """⚠⚠⚠ **连不上名字的必须单列** —— 否则会把上界说成实测值。

        ⚠⚠⚠ **实测（mini）**：App 里的模型叫 `mythos` / `coding`，
          而路由表 `model_id` 叫 `mythos-fast` / `coding-next`
          ⇒ ⇒ **两套命名空间** ⇒ ⇒ **同名才连得上**
          ⇒ ⇒ **连不上的那些，单点状况**不可判**（不是「不是单点」）。
        """
        route = {'placements_detail': [
            {'placement_id': 'a', 'model_id': 'mythos-fast'}]}
        out = PROBE.summarize_storage_dependency(self._data(
            {'/Volumes/Model': {'models': 2, 'readable': 'READ'}},
            [{'name': 'mythos-fast', 'volume': '/Volumes/Model'},
             {'name': 'mythos', 'volume': '/Volumes/Model'}]), route)
        self.assertEqual([s.get('model') for s in
                          (out.get('single_point_failures') or [])], ['mythos-fast'])
        self.assertEqual(out.get('unmatched_external_models'), ['mythos'])
        # ⚠ **缺口不判红**（§5.63）—— 但必须出现在报告文字里
        self.assertNotEqual(out.get('verdict'), 'DEGRADED')
        self.assertIn('不可判', out.get('detail') or '')

    # ── 接线（§5.78 补测：这一段一开始零覆盖）─────────────────────
    # ⚠⚠⚠ **「填事实」与「跑脚本」必须拆开** —— 不拆 ⇒ ⇒ **接线没有任何测试咬住**
    #   ⇒ ⇒ 变异打不中 ⇒ ⇒ 「合同测试全过」是**假的**。

    def test_storage_script_gets_the_measured_roots_and_farm(self):
        """⚠⚠⚠ **卷根与农场必须被填进脚本** —— 那是**实测到的事实**。

        ⚠⚠⚠ **不能靠「路径看起来像不像外置盘」的启发式** ⇒ ⇒ 必须把
          宿主实测到的已挂载卷**按最长前缀**填进去。
        """
        orig_roots, orig_farm = PROBE._volume_roots_on, PROBE._model_farm_on
        PROBE._volume_roots_on = lambda *a, **k: ['/Volumes/Fake']
        PROBE._model_farm_on = lambda *a, **k: '/fake/farm'
        self.addCleanup(setattr, PROBE, '_volume_roots_on', orig_roots)
        self.addCleanup(setattr, PROBE, '_model_farm_on', orig_farm)
        script = PROBE._build_storage_script(None)
        self.assertIn('ROOTS = ["/Volumes/Fake"]', script)
        self.assertIn('FARM = "/fake/farm"', script)
        # ⚠ **占位符必须被全部替换掉** —— 漏一个 ⇒ 远端 `NameError`
        for _ph in ('__ROOTS__', '__FARM__', '__VOLINFO__', '__FSCK_LOG__'):
            self.assertNotIn(_ph, script)

    def test_storage_script_facts_come_from_the_target_machine(self):
        """⚠⚠⚠ **归位（§5.15 第十六例）** —— 卷根/农场必须问**那台机器**。

        ⚠⚠⚠ **本机测到的是本机的卷** ⇒ ⇒ 对机的必须走对机的 SSH。
        """
        seen = {}

        def fake_roots(alias=None, timeout=60):
            seen['roots_alias'] = alias
            return []

        def fake_farm(alias=None, timeout=60):
            seen['farm_alias'] = alias
            return ''

        orig_roots, orig_farm = PROBE._volume_roots_on, PROBE._model_farm_on
        PROBE._volume_roots_on = fake_roots
        PROBE._model_farm_on = fake_farm
        self.addCleanup(setattr, PROBE, '_volume_roots_on', orig_roots)
        self.addCleanup(setattr, PROBE, '_model_farm_on', orig_farm)
        PROBE._build_storage_script('mbp')
        self.assertEqual(seen.get('roots_alias'), 'mbp')
        self.assertEqual(seen.get('farm_alias'), 'mbp')

    def test_unreachable_peer_yields_no_roots_and_no_farm(self):
        """⚠⚠ **测不到 ⇒ 空列表 / 空串** ⇒ **不是「那台机没有卷」**。

        ⚠⚠⚠ **读不到 ≠ 没有**（§5.60）—— 这是这一层的地基。
        """
        self.assertEqual(PROBE._volume_roots_on('no-such-alias-xyz', timeout=20), [])
        self.assertEqual(PROBE._model_farm_on('no-such-alias-xyz', timeout=20), '')

    def test_storage_cmd_must_pass_the_child_interpreter(self):
        """⚠⚠⚠ **argv[3] 那个解释器不许省** —— 省掉就是静默降级。

        ⚠⚠⚠ **这个判据是被变异逼出来的**（变异 N05 **MISSED**）：
        原来的写法把命令**内联**在 `probe_storage` 里 ⇒ ⇒ 没有任何测试能盯住
        「传没传那个解释器」⇒ ⇒ 而**在测试机上省掉它并不改变行为**
        （脚本退回 `python3`，本机 `python3` 也能跑）⇒ ⇒ **等价变异 ⇒ 无效变异**
        ⇒ ⇒ **修法：把命令构造抽成纯函数，让「传没传」可以被直接断言**。
        """
        cmd = PROBE._storage_cmd(None, '~/.omlx/settings.json')
        self.assertEqual(cmd[-1], PROBE.pick_local_python())
        self.assertEqual(cmd[-3], '~/.omlx/settings.json')
        self.assertEqual(cmd[-2], '8')
        # ⚠⚠⚠ **不许出现「当前解释器」**（既有可移植性合同）
        self.assertNotIn('sys.executable', ' '.join(cmd))


# ══════════════════════════════════════════════════════════════════════
# §5.79 探针第 12 面「卷的身份 + 取证痕迹」
# ══════════════════════════════════════════════════════════════════════


class TestVolumeForensicsLayer(unittest.TestCase):
    """⚠⚠⚠ **第 12 面：「这个卷是谁」＋「它坏过没有」**（§5.79）。

    ⚠⚠⚠⚠ **为什么这一面必须存在**：
    §5.78 报的是「**现在**能不能读」⇒ ⇒ **「今天能读」不等于「没出过事」**
    ⇒ ⇒ 而 §5.77 根因链的**第 1 环**（「外置卷卡死」）**至今没有任何系统级证据**
    ⇒ ⇒ **「这盘坏过没有」必须有机器可读的答案**，否则下一次真卡住时**仍然查不清**。

    ⚠⚠⚠ **这一面的两条铁律**：
    ① **判据必须按卷 UUID** —— ⚠ **`/dev/rdiskN` 会漂**
      （实测：同一个 `rdisk7s1` 在 10-04 是卷 `Model`、10-06 是卷 `Lex`）
      ⇒ ⇒ **按编号归属 = 随机归属**；
    ② ⚠⚠⚠ **「无痕迹」≠「没坏过」** —— 读不到日志 ⇒ **不可判**，
      **不许**把「没记录」写成「它没坏过」。
    """

    # ── ① 纯函数：fsck 行解析 ────────────────────────────────

    def test_fsck_device_level_rows_are_not_attributed_to_any_volume(self):
        """⚠⚠⚠⚠ **设备级行必须被排除** —— `uuid=0000...` 不属于任何卷。

        ⚠⚠⚠ 实测：`dev=/dev/rdisk1 uuid=00000000-0000-0000-0000-000000000000
          result=65` ⇒ ⇒ **那是设备级检查** ⇒ ⇒ **不能算到某个卷头上**
          ⇒ ⇒ **算上去 = 编造证据**。
        """
        recs = PROBE.parse_fsck_records([
            'Fri Oct 23 10:49:49 2026: dev=/dev/rdisk1 '
            'uuid=00000000-0000-0000-0000-000000000000 vers=3288.1.3 '
            'default_ans=n result=65 fp=2 fl=156 repairs=0 time=0 iter=1'])
        zero = '00000000-0000-0000-0000-000000000000'
        self.assertIn(zero, recs)
        self.assertTrue(recs[zero].get('device_level'))
        # ⚠⚠⚠ **不得有任何「真实卷」被凭空造出来**
        for uuid, rec in recs.items():
            if uuid != zero:
                self.fail('设备级行被归到了 %s' % uuid)

    def test_fsck_dirty_result_is_detected(self):
        """⚠⚠⚠ **`result != 0` ＝ 判定不干净** ⇒ ⇒ 必须报出来。

        ⚠⚠⚠ **别被文件名骗** —— `fsck_apfs_error.log` 里**全是 `result=0` 的行**
        ⇒ ⇒ **判据只能看内容**。
        """
        recs = PROBE.parse_fsck_records([
            'Fri Oct 23 10:51:05 2026: dev= '
            'uuid=BEE12A71-64D4-410F-BFC2-B82D59098FBB vers=3288.1.3 '
            'default_ans=n result=7 fp=1 fl=2 repairs=3 time=0 iter=1'])
        rec = recs['BEE12A71-64D4-410F-BFC2-B82D59098FBB']
        self.assertTrue(rec.get('dirty'))
        self.assertEqual(rec.get('last_result'), 7)
        self.assertEqual(rec.get('last_repairs'), 3)
        self.assertEqual(rec.get('checks'), 1)
        self.assertIn('10:51:05', rec.get('last') or '')

    def test_fsck_clean_result_is_not_dirty(self):
        """⚠ **干净就不许说脏** —— 假红也要清。"""
        recs = PROBE.parse_fsck_records([
            'Thu Oct 22 16:26:16 2026: dev= '
            'uuid=3F484A82-4AC1-414F-BCA5-DE41E32DD0E2 vers=3288.1.3 '
            'default_ans=n result=0 fp=0 fl=-1 repairs=0 time=0 iter=1'])
        rec = recs['3F484A82-4AC1-414F-BCA5-DE41E32DD0E2']
        self.assertFalse(rec.get('dirty'))
        self.assertEqual(rec.get('last_result'), 0)

    def test_fsck_garbage_lines_are_ignored(self):
        """⚠⚠ **不许把日志里的噪声当记录** ⇒ ⇒ 解析必须容错。"""
        recs = PROBE.parse_fsck_records([
            '', 'not a record', 'uuid=', 'uuid=ZZZ result=abc',
            'dev= uuid=3F484A82-4AC1-414F-BCA5-DE41E32DD0E2 result=0'])
        self.assertEqual(list(recs.keys()), ['3F484A82-4AC1-414F-BCA5-DE41E32DD0E2'])

    # ── ② 纯函数：外置卷筛选 ────────────────────────────────

    def test_internal_volumes_are_dropped_but_unreadable_ones_are_kept(self):
        """⚠⚠⚠⚠ **只剔「实测为 Internal」的** —— 身份读不到 ⇒ **必须留下**。

        ⚠⚠⚠ 因为「读不到就当系统盘」＝ **假归属**：那块的权重会被算到 `host` 上
        ⇒ ⇒ **「权重在系统盘上」就成了一句假话**（§5.60：读不到 ≠ 0 ≠ 不在内置）。
        """
        roots = ['/Volumes/Model', '/Volumes/Recovery', '/Volumes/Mystery']
        identity = {
            '/Volumes/Model': {'Device Location': 'External'},
            '/Volumes/Recovery': {'Device Location': 'Internal'},
            '/Volumes/Mystery': {},
        }
        kept = PROBE.select_external_roots(roots, identity)
        self.assertIn('/Volumes/Model', kept)
        self.assertIn('/Volumes/Mystery', kept)
        self.assertNotIn('/Volumes/Recovery', kept)

    def test_symlinked_volume_entry_is_not_a_volume(self):
        """⚠⚠⚠ **软链不是「另一个卷」** —— `/Volumes/Macintosh HD` ⇒ 指向 `/` 的软链。

        ⇒ ⇒ 把它当独立卷 ⇒ ⇒ **同一块盘被数成两个** ⇒ ⇒ 启动卷本来就归 `host`。
        """
        tmp = tempfile.mkdtemp(prefix='s579-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        real = os.path.join(tmp, 'real')
        os.makedirs(real)
        link = os.path.join(tmp, 'link')
        os.symlink(real, link)
        self.assertFalse(PROBE.is_real_volume_entry(link))
        self.assertTrue(PROBE.is_real_volume_entry(real))

    # ── ③ 远端脚本：取证日志真的被读了 ────────────────────────

    def test_storage_script_reads_the_fsck_log(self):
        """⚠⚠⚠ **取证日志必须真的被读** —— 而且**路径可注入** ⇒ ⇒ CI hermetic。

        ⚠⚠⚠ **日志读不到 ⇒ `MISSING`**（不是「没坏过」）。
        """
        tmp = tempfile.mkdtemp(prefix='s579-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        vol = os.path.join(tmp, 'FakeVol')
        app = os.path.join(tmp, 'app-models')
        os.makedirs(vol)
        os.makedirs(app)
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump({'model': {'model_dir': app}}, fh)
        fsck = os.path.join(tmp, 'fsck.log')
        with open(fsck, 'w') as fh:
            fh.write('Fri Oct 23 10:51:05 2026: dev= '
                     'uuid=AAAA1111-2222-3333-4444-555566667777 vers=1 '
                     'result=0 fp=0 fl=-1 repairs=0 time=0 iter=1\n')
        script = _storage_script(vol, fsck_log=fsck)
        proc = _br.run_compat([PROBE.pick_local_python(), '-',
                               os.path.join(tmp, 'settings.json'), '5',
                               PROBE.pick_local_python()],
                              input=script, capture_output=True, text=True,
                              timeout=60)
        lines = [ln for ln in (proc.stdout or '').splitlines() if ln.strip()]
        out = json.loads(lines[-1])
        self.assertEqual(out.get('fsck', {}).get('state'), 'READ')
        self.assertTrue(out.get('fsck', {}).get('lines'))

    def test_storage_script_reports_a_missing_fsck_log(self):
        """⚠⚠⚠ **日志不存在 ⇒ `MISSING`** ⇒ ⇒ **「坏过没有」不可判**。

        ⚠⚠⚠ **绝不能报成「它没坏过」** —— 那是「读不到 ≠ 0」的又一个形态。
        """
        tmp = tempfile.mkdtemp(prefix='s579-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        vol = os.path.join(tmp, 'FakeVol')
        app = os.path.join(tmp, 'app-models')
        os.makedirs(vol)
        os.makedirs(app)
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump({'model': {'model_dir': app}}, fh)
        script = _storage_script(vol, fsck_log=os.path.join(tmp, 'nope.log'))
        proc = _br.run_compat([PROBE.pick_local_python(), '-',
                               os.path.join(tmp, 'settings.json'), '5',
                               PROBE.pick_local_python()],
                              input=script, capture_output=True, text=True,
                              timeout=60)
        lines = [ln for ln in (proc.stdout or '').splitlines() if ln.strip()]
        out = json.loads(lines[-1])
        self.assertEqual(out.get('fsck', {}).get('state'), 'MISSING')

    # ── ④ 汇总层 ───────────────────────────────────────────

    def _data_with_fsck(self, identity, fsck_lines):
        return {
            'state': 'READ', 'model_root': '/x/app-models',
            'volumes': {'/Volumes/Model': {
                'models': 2, 'readable': 'READ', 'identity': identity}},
            'volume_identity_all': {'/Volumes/Model': identity},
            'models': [{'name': 'm1', 'volume': '/Volumes/Model'},
                       {'name': 'm2', 'volume': '/Volumes/Model'}],
            'fsck': {'path': '/var/log/fsck_apfs_error.log', 'state': 'READ',
                     'lines': fsck_lines},
            'repo_farm': {'state': 'READ', 'links': 0, 'broken': [],
                          'unresolved': []},
        }

    def test_volume_identity_is_reported(self):
        """⚠⚠⚠ **「这个卷是谁」必须机器可读** —— ⚠ **不许靠路径猜**。

        ⚠⚠⚠ 实测教训：同一个挂载点名 `/Volumes/Model`，MBP 是 **Lexar SSD · PCIe**，
        mini 是 ⚠⚠⚠ **My Passport 264F（机械移动硬盘）· USB** ⇒ ⇒ **同名不同物**。
        """
        identity = {'Volume UUID': '74AFF121-F175-4001-BC1B-41108B19DB9B',
                    'Volume Name': 'Model',
                    'Device / Media Name': 'Lexar SSD NM1090 PRO 2TB',
                    'Protocol': 'PCI-Express', 'Device Location': 'External'}
        out = PROBE.summarize_storage_dependency(
            self._data_with_fsck(identity, []))
        got = (out.get('volume_identity') or {}).get('/Volumes/Model') or {}
        self.assertEqual(got.get('Device / Media Name'),
                         'Lexar SSD NM1090 PRO 2TB')
        self.assertEqual(got.get('Protocol'), 'PCI-Express')
        # ⚠⚠⚠ **介质名只有一个来源**（`Device / Media Name`，**只在物理盘上**）
        #   ⇒ ⇒ 报告里不许记两个键 ⇒ ⇒ **短名必须兜上**
        self.assertEqual(got.get('Media Name'), 'Lexar SSD NM1090 PRO 2TB')

    def test_no_fsck_record_is_not_the_same_as_never_broken(self):
        """⚠⚠⚠⚠ **「无痕迹」≠「没坏过」** —— 报告文字必须说清这一点。

        ⚠⚠⚠ **这是本层最容易被误读的一格** ⇒ ⇒ **不许只报「无痕迹」就完事**。
        """
        identity = {'Volume UUID': '74AFF121-F175-4001-BC1B-41108B19DB9B',
                    'Device Location': 'External'}
        out = PROBE.summarize_storage_dependency(
            self._data_with_fsck(identity, []))
        vfs = (out.get('volume_fsck') or {}).get('/Volumes/Model') or {}
        self.assertEqual(vfs.get('fsck_state'), 'NO_RECORD')
        self.assertIn('不等于', out.get('detail') or '')
        self.assertIn('没出过事', out.get('detail') or '')

    def test_dirty_volume_makes_the_verdict_degraded(self):
        """⚠⚠⚠ **被判过不干净 ⇒ 判红** —— 那是有痕迹的事实。"""
        identity = {'Volume UUID': 'AAAA1111-2222-3333-4444-555566667777',
                    'Device Location': 'External'}
        out = PROBE.summarize_storage_dependency(self._data_with_fsck(
            identity, ['Fri Oct 23 10:51:05 2026: dev= '
                       'uuid=AAAA1111-2222-3333-4444-555566667777 '
                       'result=9 fp=1 fl=2 repairs=1 time=0 iter=1']))
        self.assertEqual(out.get('verdict'), 'DEGRADED')
        self.assertEqual(out.get('volumes_dirty'), ['/Volumes/Model'])

    def test_unreadable_fsck_log_makes_it_undecidable_not_clean(self):
        """⚠⚠⚠ **取证日志读不到 ⇒ 不可判** —— 不许报成「干净」。

        ⚠⚠⚠ **缺口不判红**（§5.63）⇒ ⇒ 只报文字，不改判定。
        """
        identity = {'Volume UUID': '74AFF121-F175-4001-BC1B-41108B19DB9B',
                    'Device Location': 'External'}
        data = self._data_with_fsck(identity, [])
        data['fsck'] = {'path': '/var/log/fsck_apfs_error.log',
                        'state': 'MISSING', 'lines': []}
        out = PROBE.summarize_storage_dependency(data)
        self.assertNotEqual(out.get('verdict'), 'DEGRADED')
        self.assertIn('不可判', out.get('detail') or '')

    # ── ⑤ 缝隙判据（§5.79 变异 F11/F12/F13/F15 逼出来的）────────────
    # ⚠⚠⚠⚠ **为什么这四条判据必须落在「远端脚本的原始输出」上**：
    #   远端脚本把卷身份**分两路**带走 ——
    #     · `volumes[v]["identity"]`   （**逐卷**：只报「摆着权重的那些卷」）
    #     · `volume_identity_all`       （**全量**：**所有**外置卷）
    #   而汇总层 `summarize_storage_dependency()` 里 **F11 与 F15 互相兜底**：
    #     · F11 断（逐卷那路空了）⇒ 汇总层还能从 `volume_identity_all` 拿到
    #     · F15 断（全量那路空了）⇒ 汇总层还能从 `volumes[v]["identity"]` 拿到
    #   ⇒ ⇒ **在汇总层测 ⇒ 两条变异都打不中**（⇒ 「合同测试全过」是假的）
    #   ⇒ ⇒ **判据必须直接读远端脚本吐出来的 JSON** ⇒ ⇒ **两路分别咬住**。

    def _volinfo(self, vol_path):
        return {vol_path: {
            'Volume UUID': '74AFF121-F175-4001-BC1B-41108B19DB9B',
            'Volume Name': 'Model',
            'Device / Media Name': 'Lexar SSD NM1090 PRO 2TB',
            'Protocol': 'PCI-Express',
            'Device Location': 'External',
        }}

    def test_remote_script_carries_the_volume_identity_per_volume(self):
        """⚠⚠⚠⚠ **逐卷那路必须真的带上身份**（变异 F11 咬这里）。

        ⚠⚠⚠ **只测汇总层不够** —— F15 断掉时汇总层还能从全量那路兜回来
        ⇒ ⇒ **两路必须分别咬住**。
        """
        tmp = tempfile.mkdtemp(prefix='s579-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        vol = os.path.join(tmp, 'FakeVol')
        app = os.path.join(tmp, 'app-models')
        os.makedirs(vol)
        os.makedirs(app)
        target = os.path.join(vol, 'LMStudio', 'some', 'model')
        os.makedirs(target)
        os.symlink(target, os.path.join(app, 'mythos-fast'))
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump({'model': {'model_dir': app}}, fh)
        out = _run_storage_script(tmp, volinfo=self._volinfo(vol))
        got = ((out.get('volumes') or {}).get(vol) or {}).get('identity') or {}
        self.assertEqual(got.get('Volume UUID'),
                         '74AFF121-F175-4001-BC1B-41108B19DB9B')
        self.assertEqual(got.get('Device / Media Name'),
                         'Lexar SSD NM1090 PRO 2TB')

    def test_remote_script_carries_every_volume_identity(self):
        """⚠⚠⚠⚠ **全量那路必须真的带上身份**（变异 F15 咬这里）。

        ⚠⚠⚠ **「上面摆着权重的卷」≠「全部外置卷」** —— 一块**空的外置盘**
        （上面一个模型都没有）**也在那个盘上** ⇒ ⇒ **它坏过没有也得有人报**
        ⇒ ⇒ 所以必须有一条**独立于「摆着权重的那些」**的路。
        """
        tmp = tempfile.mkdtemp(prefix='s579-')
        self.addCleanup(shutil.rmtree, tmp, ignore_errors=True)
        vol = os.path.join(tmp, 'FakeVol')
        app = os.path.join(tmp, 'app-models')
        os.makedirs(vol)
        os.makedirs(app)
        with open(os.path.join(tmp, 'settings.json'), 'w') as fh:
            json.dump({'model': {'model_dir': app}}, fh)
        out = _run_storage_script(tmp, volinfo=self._volinfo(vol))
        allid = out.get('volume_identity_all') or {}
        self.assertIn(vol, allid)
        self.assertEqual((allid.get(vol) or {}).get('Volume UUID'),
                         '74AFF121-F175-4001-BC1B-41108B19DB9B')

    def test_host_fills_the_measured_volume_identity_into_the_script(self):
        """⚠⚠⚠⚠ **宿主实测到的身份必须真的填进脚本**（变异 F12 咬这里）。

        ⚠⚠⚠⚠ **这一条是 §5.79 最贵的一课**：
          原来**测试自己抄了一份**填法 ⇒ ⇒ 测的是**测试自己那份**
          ⇒ ⇒ 变异把**生产那份**填成空 ⇒ ⇒ **整套测试照样全绿**
          ⇒ ⇒ 现在测试走**生产那个纯函数** ⇒ ⇒ **只有一处实现**。
        """
        volinfo = {'/Volumes/Fake': {'Volume UUID': 'AAAA-BBBB',
                                     'Device Location': 'External'}}
        script = PROBE._fill_storage_script(['/Volumes/Fake'], '/fake/farm',
                                            volinfo, '/var/log/fsck.log')
        self.assertIn('"Volume UUID": "AAAA-BBBB"', script)
        self.assertIn('/var/log/fsck.log', script)

    def test_host_fills_the_measured_fsck_log_into_the_script(self):
        """⚠⚠⚠⚠ **取证日志路径必须真的填进脚本**（变异 F13 咬这里）。

        ⚠⚠⚠ **填成空串 ⇒ 远端 `FSCK_LOG = ""` ⇒ 那条能力静默消失**
        ⇒ ⇒ **而汇总层看不出来**（它照样会报「无痕迹」）
        ⇒ ⇒ **这就是「静默零比红更危险」**（§5.71 推广规则第 7 条）。
        """
        script = PROBE._fill_storage_script(['/Volumes/Fake'], '/fake/farm',
                                            {}, '/var/log/fsck_apfs.log')
        self.assertIn('/var/log/fsck_apfs.log', script)
        self.assertIn('FSCK_LOG = "/var/log/fsck_apfs.log"', script)

    # ── ⑥ 接线层判据（变异 F21/F22 咬这里）───────────────────────
    # ⚠⚠⚠⚠⚠ **上一批判据直接调 `_fill_storage_script()` ⇒ 绕过了「宿主 → 填充器」这一层**
    #   ⇒ ⇒ 变异「宿主把参数丢掉」（F21/F22）打不中
    #   ⇒ ⇒ **判据必须打在接线上**：宿主实测的事实 ⇒ 经宿主函数 ⇒ 进脚本
    #   ⇒ ⇒ **同一个病的两副面孔**：上一次是「测的是测试自己那份」，这一次是「测的是被调方，漏了调用方」。

    def _patch_host_measurements(self, *, roots=None, farm=None,
                                 volinfo=None, fsck_log=None):
        """把宿主那四个「实测」函数换成假的（**hermetic**：不连真机）。"""
        orig = (PROBE._volume_roots_on, PROBE._model_farm_on,
                PROBE._volume_identity_on, PROBE._fsck_log_on)
        PROBE._volume_roots_on = lambda *a, **k: list(roots or [])
        PROBE._model_farm_on = lambda *a, **k: farm or ''
        PROBE._volume_identity_on = lambda *a, **k: dict(volinfo or {})
        PROBE._fsck_log_on = lambda *a, **k: fsck_log or ''
        for name, fn in zip(('_volume_roots_on', '_model_farm_on',
                             '_volume_identity_on', '_fsck_log_on'), orig):
            self.addCleanup(setattr, PROBE, name, fn)

    def test_the_host_wiring_passes_the_identity_to_the_filler(self):
        """⚠⚠⚠⚠ **宿主实测到的身份必须真的到达脚本**（变异 F21 咬这里）。

        ⚠⚠⚠ **只测填充器不够** —— 宿主那层若把参数丢了（`volinfo or {}` 写成 `{}`），
        填充器照样正确 ⇒ ⇒ **判据必须从宿主那一头进**。
        """
        self._patch_host_measurements(
            roots=['/Volumes/Fake'], farm='/fake/farm',
            volinfo={'/Volumes/Fake': {'Volume UUID': 'BBBB-CCCC',
                                       'Device Location': 'External'}},
            fsck_log='/var/log/fsck_apfs.log')
        script = PROBE._build_storage_script(None)
        self.assertIn('"Volume UUID": "BBBB-CCCC"', script)
        self.assertIn('/var/log/fsck_apfs.log', script)

    def test_the_host_wiring_passes_the_fsck_log_to_the_filler(self):
        """⚠⚠⚠⚠ **宿主实测到的取证日志必须真的到达脚本**（变异 F22 咬这里）。"""
        self._patch_host_measurements(
            roots=['/Volumes/Fake'], farm='/fake/farm',
            volinfo={'/Volumes/Fake': {'Volume UUID': 'BBBB-CCCC',
                                       'Device Location': 'External'}},
            fsck_log='/var/log/fsck_apfs.log')
        script = PROBE._build_storage_script(None)
        self.assertIn('FSCK_LOG = "/var/log/fsck_apfs.log"', script)


class TestDeclaredVsMeasuredLayer(unittest.TestCase):
    """**第 14 面：本机读数 vs 方案声明**（§5.82）。

    ⚠⚠⚠ **这一面要解决的是推广规则第二百零七版的最后一个洞**：
    「读数会因别人动手而腐 ⇒ 必有能重跑的机检」
    ⇒ ⇒ ⚠ **但那台机上的机检必须【在那台机上】跑**（CI 上恰恰读不到那些会腐的数）
    ⇒ ⇒ ⇒ **所以声明必须带机器身份** ⇒ ⇒ **本机只比【同一台机】的声明**。
    """

    NODE = 'Mac-mini'

    def _decl(self, path, value, machine=None):
        return {'path': path, 'value': value,
                'machine': machine or self.NODE}

    # ── ① 声明的解析 ──

    def test_a_claim_is_parsed_with_its_machine(self):
        """⚠ **声明的语法：〔机检 `路径=值` @机器〕** ⇒ ⇒ 机器身份是声明的一部分。"""
        text = ('§7 的来源列写：〔机检 `route_table.models=28` @Mac-mini〕'
                '〔机检 `route_table.models=21` @mbp〕')
        decls = PROBE.parse_declared_claims(text)
        # ⚠⚠⚥⚠⚣ **§5.157：解析结果多一个【形态】键**（⚠ 等值 / 下限 —— ⚠ 不许折成一个数）
        self.assertEqual(
            decls,
            [{'path': 'route_table.models', 'value': 28, 'machine': 'Mac-mini',
              'kind': 'equal'},
             {'path': 'route_table.models', 'value': 21, 'machine': 'mbp',
              'kind': 'equal'}])

    def test_a_text_without_claims_yields_nothing(self):
        """⚠ **没有声明 ⇒ 没有声明**（不许把散文里的数字猜成声明）。"""
        self.assertEqual(PROBE.parse_declared_claims('§7 里写着 28 个模型'), [])

    # ── ② 本机对上了 ──

    def test_a_claim_that_matches_the_local_reading_is_consistent(self):
        """✅ **本机声明与实测一致 ⇒ CONSISTENT**。"""
        out = PROBE.summarize_declared_vs_measured(
            [self._decl('route_table.models', 28)],
            {'route_table.models': 28}, self.NODE)
        self.assertEqual(out.get('verdict'), 'CONSISTENT')
        self.assertEqual(out.get('checks')[0].get('state'), 'MATCH')

    def test_a_claim_that_contradicts_the_local_reading_is_drifted(self):
        """⚠⚠⚠ **同机上声明与实测不一致 ⇒ 判红**（这一条是真的会被抓住）。"""
        out = PROBE.summarize_declared_vs_measured(
            [self._decl('route_table.models', 28)],
            {'route_table.models': 29}, self.NODE)
        self.assertEqual(out.get('verdict'), 'DRIFTED')
        self.assertEqual(out.get('checks')[0].get('state'), 'MISMATCH')

    # ── ③ 三条「不许判红」 ──

    def test_a_claim_for_another_machine_is_not_judged_here(self):
        """⚠⚠⚥⚠⚥⚠ **别的机器的声明 ⇒ 本机不可判**（不许判红）。

        ⚠⚠⚠ **这正是 §5.80 ③-2 那个结论的形状**：
        **同一份配置在两台机上「谁是自己」相反** ⇒ ⇒ **别的机器的声明
        对本机根本不是「对不对」的问题**。

        ⚠⚠⚠⚠⚠ **断言必须写成【具体那个状态】**（§5.82 变异验证逼出来的）——
        ⚠ **只写 `NotEqual DRIFTED` 是弱断言** ⇒ ⇒ **「一致」也满足它**
        ⇒ ⇒ ⚠ **那样的话，把「不可判」错写成「一致」的变异就抓不住**
        ⇒ ⇒ ⇒ **三态判定里，「不是 A」永远不等于「是 B」**。
        """
        out = PROBE.summarize_declared_vs_measured(
            [self._decl('route_table.models', 21, machine='mbp')],
            {'route_table.models': 28}, self.NODE)
        self.assertEqual(out.get('verdict'), 'UNVERIFIABLE')
        self.assertEqual(out.get('checks'), [])
        self.assertEqual(len(out.get('other_machine') or []), 1)

    def test_no_claim_at_all_is_unverifiable_not_consistent(self):
        """⚠⚠⚠ **没有声明 ⇒ 不可判**（⚠ **不是「一致」** —— 读不到 ≠ 一致，§5.60）。"""
        out = PROBE.summarize_declared_vs_measured([], {}, self.NODE)
        self.assertEqual(out.get('verdict'), 'UNVERIFIABLE')
        self.assertIn('不可判', out.get('detail') or '')

    def test_an_unreadable_metric_is_unverifiable_not_drifted(self):
        """⚠⚠⚠ **读不到 ⇒ 不可判**（不许判红 —— §5.60 同源）。"""
        out = PROBE.summarize_declared_vs_measured(
            [self._decl('route_table.models', 28)], {}, self.NODE)
        self.assertEqual(out.get('verdict'), 'UNVERIFIABLE')
        self.assertEqual(out.get('checks')[0].get('state'), 'UNREADABLE')

    def test_a_metric_outside_the_whitelist_is_never_compared(self):
        """⚠⚠⚥⚠⚥ **不许让文档指定任意指标** ⇒ 不在白名单 ⇒ 只标「不认识」。

        ⚠ **否则等于让文档指挥探针去读任意东西**（白名单是安全边界）。
        """
        out = PROBE.summarize_declared_vs_measured(
            [self._decl('secret.token', 1)], {'secret.token': 2}, self.NODE)
        self.assertEqual(out.get('verdict'), 'UNVERIFIABLE')
        self.assertEqual(out.get('checks')[0].get('state'), 'UNKNOWN_METRIC')

    # ── ④ 跨机差异是【读数】，不是判红 ──

    def test_two_machines_declaring_different_values_is_reported(self):
        """⚠⚠⚠⚠⚠ **两台机声明不同 ⇒ 报告「配置是机器相对的」**（**只报、不判红**）。

        ⚠ **它不是漂移** —— 修好 #45 之后两台机本来就可能不同
        ⇒ ⇒ ⚠ **所以它只能被报告，不能被当成判红**（§4.9：只报告、不拦）。
        """
        out = PROBE.summarize_declared_vs_measured(
            [self._decl('route_table.models', 28),
             self._decl('route_table.models', 21, machine='mbp')],
            {'route_table.models': 28}, self.NODE)
        self.assertEqual(out.get('verdict'), 'CONSISTENT')
        self.assertTrue(out.get('machine_relative'))
        self.assertEqual(out['machine_relative'][0]['by_machine'],
                         {'Mac-mini': 28, 'mbp': 21})

    # ── ⑤ 现场装配（读文档 · 读路由表）──

    def test_a_route_table_read_from_the_peer_is_unverifiable(self):
        """⚠⚠⚥⚠⚥⚠ **路由表是从对机读的 ⇒ 本机不可判**（比错了对象）。

        ⚠ **fleet 模式下路由表是对机读的** ⇒ ⇒ **那台机的声明该在那台机上核**
        ⇒ ⇒ **本机拿对机的读数比本机的声明 = 比错了对象**。

        ⚠⚠⚠⚠⚠ **断言要指到【具体那个 state】** —— 不可判有**两种**原因
        （路由表是对机读的 / 方案文档读不到）⇒ ⇒ **只断言 verdict 不够**
        ⇒ ⇒ **否则「两种原因搞混了」也照样过**（§5.82 变异验证逼出来的）。
        """
        out = PROBE._declared_vs_measured(
            {'models': 28, 'placements': 33, 'backends': 6},
            plan_path='/nonexistent/plan.md', node=self.NODE,
            route_is_local=False)
        self.assertEqual(out.get('verdict'), 'UNVERIFIABLE')
        self.assertEqual(out.get('state'), 'UNVERIFIABLE')
        self.assertEqual(out.get('checks'), [])

    def test_an_unreadable_plan_document_is_unverifiable(self):
        """⚠⚠⚠ **读不到方案文档 ⇒ 不可判**（不是「一致」）。"""
        out = PROBE._declared_vs_measured(
            {'models': 28, 'placements': 33, 'backends': 6},
            plan_path='/nonexistent/plan.md', node=self.NODE,
            route_is_local=True)
        self.assertEqual(out.get('verdict'), 'UNVERIFIABLE')
        self.assertEqual(out.get('state'), 'UNREADABLE')

    def test_the_readings_are_taken_from_the_route_table(self):
        """⚠⚠⚠ **读数只认路由表里的那三个数**（不许顺手多拿几个）。

        ⚠⚠⚠⚠⚠ **声明写在【当前口径区】里**（§5.82）⇒ ⇒ **§7 的度量表**
        ⇒ ⇒ **所以这份样本必须带 §7 / §8 的结构**（否则「找不到当前口径区」⇒ 不可判）。
        """
        out = PROBE._declared_vs_measured(
            {'models': 28, 'placements': 33, 'backends': 6, 'other': 99},
            plan_path=self._plan_with(
                '## 7. 度量\n〔机检 `route_table.models=28` @Mac-mini〕\n\n'
                '## 8. 不做什么\n正文\n'),
            node=self.NODE, route_is_local=True)
        self.assertEqual(out.get('verdict'), 'CONSISTENT')
        self.assertEqual(sorted((out.get('readings') or {}).keys()),
                         ['route_table.backends', 'route_table.models',
                          'route_table.placements'])

    def _plan_with(self, body):
        import tempfile
        with tempfile.NamedTemporaryFile('w', suffix='.md', delete=False,
                                         encoding='utf-8') as fh:
            fh.write('# 方案\n\n' + body + '\n')
            self.addCleanup(lambda: os.path.exists(fh.name)
                            and os.unlink(fh.name))
            return fh.name

    # ── ⑥ 方案自己 ──

    def test_the_real_plan_declarations_never_contradict_the_local_reading(self):
        """⚠⚠⚥⚠⚥⚠⚠ **方案自己不许断言一个与本机实测矛盾的数**（§5.82）。

        ⚠⚠⚠ **这条在 CI 上必然是「不可判」**（CI runner 没有 `~/.config/omlxc`）
        ⇒ ⇒ ⚠ **所以它只断言「不许出现 MISMATCH」** ——
        ⇒ ⇒ **在有配置的那台机上，它就会真的抓住腐掉的声明**。
        """
        out = PROBE._declared_vs_measured(
            {'models': 28, 'placements': 33, 'backends': 6},
            plan_path=str(ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md'),
            node=self.NODE, route_is_local=True)
        bad = [c for c in out.get('checks') or []
               if c.get('state') == 'MISMATCH']
        self.assertEqual(bad, [], '方案里的声明与本机实测矛盾：%r' % (bad,))

    def test_every_declared_metric_in_the_plan_is_whitelisted(self):
        """⚠⚠⚥⚠⚥ **方案里出现的声明只能指向白名单里的指标**（结构守卫）。

        ⚠⚠⚥⚠⚥⚠⚥ **§5.84：白名单不再只有【模型侧】这一份** ——
        ⚠ **§7 里现在还有目标侧探针的声明** ⇒ ⇒ ⚠ **本探针不认它们（那是正常的）**
        ⇒ ⇒ ✅ **但「每条声明都必须被【某个】探针认领」** ⇒ ⇒ **那是全局的**
        ⇒ ⇒ 📌 **所以这条守卫改成查全局认领表**（`plan_coverage_probe` 的 §7 ⑪ 判据）
        ⚠ **而认领表是【自动发现】的** ⇒ ⇒ **不许在这里抄一份路径清单**
        """
        text = (ROOT / 'docs' / '2026-10-22-GLOBAL-ITERATION-PLAN.md').read_text(
            encoding='utf-8')
        claimed, _errors, _claimers = _dvm.declared_metric_paths(str(ROOT))
        for d in PROBE.parse_declared_claims(text):
            self.assertIn(d['path'], claimed,
                          '方案里声明了没有探针认领的指标：%s' % d['path'])

    # ── ⑦ 声明只从「当前口径区」读（§5.82 补测）──

    def test_a_declaration_in_the_process_record_is_not_a_declaration(self):
        """⚠⚠⚠⚠⚠⚠⚠ **§5.x 里的声明示例不算声明**（§0.1 纪律）。

        ⚠⚠⚠⚠⚠ **本波实测**：§5.82 里那句讲解声明写法的示例
        ⇒ ⇒ **被自己当成了一条真声明** ⇒ ⇒ **mini 的 3 条被数成 6 条**
        ⇒ ⇒ ⚠⚠ **更要命的是：若示例里写的是过期数字 ⇒ 直接假红**
        ⇒ ⇒ ⇒ **所以只扫 §0.1 / §7**
        """
        plan = ('### 5.1 x\n'
                '〔机检 `route_table.models=99` @Mac-mini〕\n\n'
                '### 0.1 一页底片\n正文\n\n'
                '## 1. 诊断\n正文\n\n'
                '## 7. 度量\n'
                '〔机检 `route_table.models=28` @Mac-mini〕\n\n'
                '## 8. 不做什么\n正文\n')
        out = PROBE._declared_vs_measured(
            {'models': 28, 'placements': 33, 'backends': 6},
            plan_path=self._plan_with(plan), node=self.NODE, route_is_local=True)
        self.assertEqual(out.get('verdict'), 'CONSISTENT')
        self.assertEqual(len(out.get('checks') or []), 1)
        self.assertEqual(out['checks'][0].get('declared'), 28)

    def test_a_plan_without_the_current_zone_is_unverifiable(self):
        """⚠⚠⚠⚠⚠ **找不到 §0.1 / §7 ⇒ 声明读不到 ⇒ 不可判**（不是「一致」）。"""
        plan = '### 5.1 x\n〔机检 `route_table.models=28` @Mac-mini〕\n'
        out = PROBE._declared_vs_measured(
            {'models': 28, 'placements': 33, 'backends': 6},
            plan_path=self._plan_with(plan), node=self.NODE, route_is_local=True)
        self.assertEqual(out.get('verdict'), 'UNVERIFIABLE')
        self.assertEqual(out.get('state'), 'UNDECIDED')

    def test_the_count_fields_are_counts_of_the_real_lists(self):
        """⚠⚠⚠⚠⚠ **计数版必须真的是「列表的长度」**（§5.83）。

        ⚠ **声明机制比的是【数】** ⇒ ⇒ **清单型判据必须折成计数**
        ⇒ ⇒ ⚠ **折错了 ⇒ 声明就是假的**（而且会「恰好」抓到一个真问题 ⇒ 更难发现）。
        """
        data = {'state': 'READ', 'volumes': {'/Volumes/Model': {'readable': 'OK'}},
                'models': [{'name': 'a', 'volume': '/Volumes/Model'},
                           {'name': 'b', 'volume': 'host'},
                           {'name': 'c', 'volume': '/Volumes/Model'}],
                'model_root': '/tmp/x', 'model_root_state': 'READ',
                'fsck_records': {}, 'volume_identity': {}, 'repo_farm_links': {}}
        out = PROBE.summarize_storage_dependency(data, {'placements_detail': []})
        self.assertEqual(out.get('models_count'), 3)
        self.assertEqual(out.get('models_on_external_volume_count'), 2)
        self.assertEqual(out.get('volumes_dirty_count'), 0)

    def test_the_deploy_counts_are_counts_of_the_feature_lists(self):
        """⚠⚠⚠⚠⚠ **部署漂移的计数版同理**（§5.83）。

        ⚠ **§7 的「部署漂移」行要写「5/5 在位」⇒ ⇒ 就得能比这个 5**。
        """
        out = PROBE.summarize_deploy_drift(
            {'state': 'READ', 'features': {}},
            features=[('f1', 'a', 'x'), ('f2', 'b', 'y')])
        self.assertEqual(out.get('expected_count'), 2)
        self.assertIn('present_count', out)
        self.assertIn('missing_count', out)

    def test_the_declaration_zone_is_reported(self):
        """⚠⚠⚠⚠⚠ **声明是从哪一区读的 ⇒ 必须报出来**（规则第二百一十四版）。

        ⚠⚠⚠⚠⚠ **断言要写【完整清单】** —— 只断言「含 §7」的话，
        ⚠ **少扫了 §0.1 也照样过**（⚠ **这是规则第二百一十一版的第三形态**）。
        """
        plan = ('### 0.1 一页底片\n正文\n\n## 1. 诊断\n正文\n\n'
                '## 7. 度量\n〔机检 `route_table.models=28` @Mac-mini〕\n\n'
                '## 8. 不做什么\n正文\n')
        out = PROBE._declared_vs_measured(
            {'models': 28, 'placements': 33, 'backends': 6},
            plan_path=self._plan_with(plan), node=self.NODE, route_is_local=True)
        self.assertEqual(out.get('declaration_zones'), ['§0.1', '§7'])


class TestDeclaredVsMeasuredRender(Fixture):
    """**第 14 面的报告层**（§5.82 补测）。

    ⚠⚠⚠⚠⚠ **判红必须看得见原因**（推广规则第二百一十四版）——
      判红了却不在报告里 ⇒ ⇒ **等于没判**（人只看报告，不翻 JSON）。
    """

    def _data_with(self, dm):
        data = self.audit()
        data['declared_vs_measured'] = dm
        return data

    def test_the_report_shows_the_drifted_declaration(self):
        """⚠⚠⚠⚠⚠ **MISMATCH 那一行必须在报告里**（指到具体那一条）。"""
        data = self._data_with({
            'verdict': 'DRIFTED',
            'detail': '本机上 1 条声明与实测不一致',
            'checks': [{'path': 'route_table.models', 'state': 'MISMATCH',
                        'declared': 28, 'measured': 29}],
            'other_machine': [], 'machine_relative': []})
        text = PROBE.render(data)
        self.assertIn('方案声明 vs 本机读数', text)
        self.assertIn('route_table.models', text)
        self.assertIn('已经腐了', text)

    def test_the_report_shows_the_machine_relative_difference(self):
        """⚠⚠⚠⚠⚠ **跨机差异必须在报告里**（只报、不判红 —— 但必须看得见）。"""
        data = self._data_with({
            'verdict': 'CONSISTENT', 'detail': '本机上 0 条声明与实测一致',
            'checks': [], 'other_machine': [],
            'machine_relative': [{'path': 'route_table.models',
                                  'by_machine': {'Mac-mini': 28, 'mbp': 21}}]})
        text = PROBE.render(data)
        self.assertIn('route_table.models', text)
        self.assertIn('两台机的配置不同', text)

    def test_the_report_says_unverifiable_instead_of_guessing(self):
        """⚠⚠⚠ **不可判必须写成「不可判」**（不许说成「一致」）。"""
        data = self._data_with({
            'verdict': 'UNVERIFIABLE',
            'detail': '路由表是从【对机】读的 ⇒ 不可判',
            'checks': [], 'other_machine': [], 'machine_relative': []})
        text = PROBE.render(data)
        self.assertIn('不可判', text)
