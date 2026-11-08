"""Studio health probe contracts —— **把假阴性钉死**。

⚠⚠⚥⚠▣ **这一层守的是本波最贵的一个缺陷**（⚠ **2026-11-08 实测**）：

  ⚠ **omlx 的 `auth.allow_unauthenticated_inference = False`**（⚠ 两台 studio 都实测过）
  ⇒ ⇒ **无鉴权探 `/v1/models` 必然得 401**
  ⇒ ⇒ **而 `urllib.error.HTTPError` 是 `URLError` 的子类**
  ⇒ ⇒ **旧代码那个 `except (OSError, URLError): pass` 把 401 一起吞了**
  ⇒ ⇒ **⇒ 无论后端活没活，回执都写 `NOT_RUNNING_OR_UNREACHABLE`**
  ⇒ ⇒ ⚠ **⇒ 那就是「恒假阴性」**（⚠ 实测：两台 studio 的 omlx 都活着，回执却一直在说「不在」）

⚠⚠⚥ **⚠ 401 与「连不上」必须分成不同的态** ——
  ⚠ **收到 401 ⇒ 【服务器是活的】**（⚠ 这是被 401 证实的）
  ⇒ ⇒ **不许折成「不可达」**（⚠ 那是把「要凭据」说成「不存在」）

⚠⚠⚥⚠▣ **⚠ 身份不许硬编码** ——
  ⚠ 旧代码把 `node_id` 写死成 `ai-infer-01`，⚠ **而那份配置随 release 下发到每一台机**
  ⇒ ⇒ **两台 studio 的回执写的是同一个 id** ⇒ ⇒ **回执串机**
  ⇒ ⇒ **⇒ 本层钉住：身份必须来自每机自持的来源，且状态要分三态**
  （⚠ `PROVEN` / `DECLARED` / `HOSTNAME` —— ⚠ 候选不是判定）

⚠ **只用标准库**（⚠ 不引第三方）⇒ ⇒ **CI 上恒定可跑**。
⚠ **不读机器状态**：⚠ 端口用一个临时回环 HTTP 服务 ⇒ ⇒ **不碰任何真机**。
"""
from __future__ import annotations

import importlib.util
import json
import os
import socket
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
OPS = ROOT / 'ops/studio'
sys.path.insert(0, str(OPS))


def load(name, file):
    """⚠ **按路径加载**（⚠ 不污染真仓模块名 ⇒ 夹具不会顶掉真模块）。"""
    spec = importlib.util.spec_from_file_location(name, OPS / file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


health = load('studio_health_probe_contract', 'health.py')


class _Handler(BaseHTTPRequestHandler):
    """⚠ **一个只会说 401 或 200 的后端**（⚠ 够验「鉴权有没有被带上」）。"""

    def do_GET(self):  # noqa: N802 —— BaseHTTPRequestHandler 的命名约定
        self.server.seen.append(self.headers.get('Authorization'))
        if getattr(self.server, 'require_key', None) is not None:
            if self.headers.get('Authorization') != 'Bearer ' + self.server.require_key:
                self.send_response(401)
                self.end_headers()
                self.wfile.write(b'unauthorized')
                return
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"data":[]}')

    def log_message(self, *args):  # noqa: D102 —— 静默，别把 CI 日志淹了
        pass


class _Backend:
    """⚠ **临时回环后端**（⚠ 端口 0 ⇒ 操作系统挑一个 ⇒ 不会撞任何真服务）。"""

    def __init__(self, require_key=None):
        self.httpd = HTTPServer(('127.0.0.1', 0), _Handler)
        self.httpd.require_key = require_key
        self.httpd.seen = []
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()

    @property
    def url(self):
        return 'http://127.0.0.1:%d/v1/models' % self.port

    @property
    def seen(self):
        return list(self.httpd.seen)


def _closed_port():
    """⚠ **一个确定没人听的端口**（⚠ 连它必定被拒 ⇒ 模拟「后端不在」）。"""
    sock = socket.socket()
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class ProbeDistinguishesUnauthorizedFromUnreachable(unittest.TestCase):
    """① **401 与「连不上」不许折成一个态**。"""

    def test_a_401_without_a_key_is_not_reported_as_unreachable(self):
        """⚠⚠⚥⚠▣ **⚠ 这就是那个假阴性**（⚠ 旧代码在这里写「不可达」）。

        ⚠ **401 证明服务器是活的** ⇒ ⇒ **不许说它不在**。
        """
        with _Backend(require_key='right') as backend:
            result = health.probe_backend(backend.url, None)
        self.assertEqual(result['http_status'], 401)
        self.assertEqual(result['status'], 'REACHABLE_AUTH_REQUIRED')
        self.assertNotEqual(result['status'], 'NOT_RUNNING_OR_UNREACHABLE')

    def test_a_401_with_a_key_still_reports_the_server_as_reachable(self):
        """⚠⚠⚥ **⚠ key 存在但被拒 ⇒ 那是【key 过期】，不是【服务不在】**。"""
        with _Backend(require_key='right') as backend:
            result = health.probe_backend(backend.url, 'wrong')
        self.assertEqual(result['http_status'], 401)
        self.assertEqual(result['status'], 'REACHABLE_AUTH_REQUIRED')

    def test_a_200_is_reachable_but_not_functionally_verified(self):
        """⚠ **200 也只是「够得着」**（⚠ 没验功能 ⇒ 不许折成「业务正常」）。"""
        with _Backend() as backend:
            result = health.probe_backend(backend.url, None)
        self.assertEqual(result['status'], 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED')
        self.assertEqual(result['http_status'], 200)

    def test_a_refused_connection_is_the_only_unreachable_case(self):
        """⚠ **只有「连不上」才叫不可达**（⚠ 401/403 一律不算）。"""
        url = 'http://127.0.0.1:%d/v1/models' % _closed_port()
        result = health.probe_backend(url, None)
        self.assertEqual(result['status'], 'NOT_RUNNING_OR_UNREACHABLE')
        self.assertIsNone(result['http_status'])


class ProbeCarriesTheCredentialWithoutEchoingIt(unittest.TestCase):
    """② **凭据要带上，但绝不许回显**。"""

    def test_the_bearer_header_carries_the_key(self):
        """⚠⚠⚥ **⚠ 鉴权必须真的被带上**（⚠ 不带 ⇒ 必然 401 ⇒ 假阴性）。"""
        with _Backend(require_key='the-key') as backend:
            health.probe_backend(backend.url, 'the-key')
            seen = backend.seen
        self.assertEqual(seen, ['Bearer the-key'])

    def test_no_key_means_no_authorization_header(self):
        """⚠ **没 key 就不许瞎编一个头**（⚠ 不许发空 Bearer）。"""
        with _Backend() as backend:
            health.probe_backend(backend.url, None)
            seen = backend.seen
        self.assertEqual(seen, [None])

    def test_the_probe_result_never_carries_the_key(self):
        """⚠⚠⚥⚠▣ **⚠ 回执不许带密钥**（⚠ 回执会被汇总、会被外发）。"""
        with _Backend(require_key='the-key') as backend:
            result = health.probe_backend(backend.url, 'the-key')
        self.assertNotIn('the-key', json.dumps(result))

    def test_read_admin_key_reports_mode_and_source_but_never_echoes(self):
        """⚠ **只报存在性 ＋ 权限**（⚠ 值要留在本机）。"""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            path = home / '.omlx/admin_api_key'
            path.parent.mkdir(parents=True)
            path.write_text('secret-value\n')
            path.chmod(0o600)
            key, source, mode = health.read_admin_key(home)
        self.assertEqual(key, 'secret-value')
        self.assertEqual(source, 'FILE')
        self.assertEqual(mode, '0o600')

    def test_a_missing_key_file_is_absent_not_empty_credentials(self):
        """⚠⚠⚥ **⚠「读不到」≠「没设鉴权」**（⚠ 两件事，不许折）。"""
        with tempfile.TemporaryDirectory() as tmp:
            key, source, mode = health.read_admin_key(Path(tmp))
        self.assertIsNone(key)
        self.assertEqual(source, 'ABSENT')
        self.assertIsNone(mode)


class NodeIdentityIsPerMachine(unittest.TestCase):
    """③ **身份不许硬编码、不许两台机共用**。"""

    def test_the_environment_variable_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.dict(os.environ, {'WORK_AGENT_NODE_ID': 'unit-studio-01'}):
                node_id, source, state = health.resolve_node_id(home=Path(tmp))
        self.assertEqual((node_id, source, state), ('unit-studio-01', 'ENV', 'PROVEN'))

    def test_a_per_machine_file_is_proven_and_wins_over_the_declaration(self):
        """⚠⚠⚥⚠▣ **⚠ 每机自持的来源才叫身份**（⚠ 声明不算）。"""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            path = home / '.local/share/work-agent/node-id'
            path.parent.mkdir(parents=True)
            path.write_text('unit-studio-01\n')
            path.chmod(0o600)
            config = home / 'studio.json'
            config.write_text(json.dumps({'node_id': 'ai-infer-01',
                                          'backend_bind': '127.0.0.1',
                                          'backend_port': 8000}))
            node_id, source, state = health.resolve_node_id(config_path=config, home=home)
        self.assertEqual((node_id, source, state), ('unit-studio-01', 'LOCAL_FILE', 'PROVEN'))

    def test_the_shipped_declaration_is_only_declared_not_proven(self):
        """⚠⚠⚥⚠▣ **⚠ 随 release 下发的 id 区分不了机器** ⇒ 状态必须是 `DECLARED`。

        ⚠ **不许把它折成 `PROVEN`**（⚠ 那是把「声明」说成「判定」）。
        """
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            config = home / 'studio.json'
            config.write_text(json.dumps({'node_id': 'ai-infer-01',
                                          'backend_bind': '127.0.0.1',
                                          'backend_port': 8000}))
            node_id, source, state = health.resolve_node_id(config_path=config, home=home)
        self.assertEqual(node_id, 'ai-infer-01')
        self.assertEqual(source, 'DECLARED_CONFIG')
        self.assertEqual(state, 'DECLARED')
        self.assertNotEqual(state, 'PROVEN')

    def test_two_machines_do_not_share_a_node_id(self):
        """⚠⚠⚥⚠▣ **⚠ 串机的那条防线**（⚠ 两台机必须报出不同的 id）。"""
        with tempfile.TemporaryDirectory() as one, tempfile.TemporaryDirectory() as two:
            for home, value in ((Path(one), 'studio-01'), (Path(two), 'unit-studio-01')):
                path = home / '.local/share/work-agent/node-id'
                path.parent.mkdir(parents=True)
                path.write_text(value + '\n')
                path.chmod(0o600)
            first, _, _ = health.resolve_node_id(home=Path(one))
            second, _, _ = health.resolve_node_id(home=Path(two))
        self.assertNotEqual(first, second)
        self.assertEqual((first, second), ('studio-01', 'unit-studio-01'))

    def test_the_hostname_fallback_is_marked_as_such(self):
        """⚠ **兜底用主机名可以，但状态得说清它不是舰队身份**。"""
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            config = home / 'studio.json'
            # ⚠ **这份声明里【没有】 node_id**（⚠ ⇒ 才轮得到主机名兜底）
            config.write_text(json.dumps({'backend_bind': '127.0.0.1',
                                          'backend_port': 8000}))
            with patch.dict(os.environ, {}, clear=False):
                os.environ.pop('WORK_AGENT_NODE_ID', None)
                node_id, source, state = health.resolve_node_id(config_path=config, home=home)
        self.assertEqual(source, 'HOSTNAME')
        self.assertEqual(state, 'HOSTNAME')
        self.assertTrue(node_id)


class MainWritesAnHonestReceipt(unittest.TestCase):
    """④ **回执本身不许说谎**。"""

    def _run_main(self, home, endpoint, env=None):
        state = home / 'state'
        environ = {'WORK_AGENT_STATE_ROOT': str(state)}
        environ.update(env or {})
        with patch.dict(os.environ, environ, clear=False):
            with patch.object(health, 'health_endpoint', return_value=endpoint):
                with patch.object(Path, 'home', return_value=home):
                    health.main()
        return json.loads((state / 'health-latest.json').read_text())

    def test_a_live_backend_is_not_reported_as_unreachable(self):
        """⚠⚠⚥⚠▣ **⚠ 端到端**：⚠ 后端活着 ⇒ 回执不许写「不可达」。"""
        with tempfile.TemporaryDirectory() as tmp, _Backend(require_key='k') as backend:
            home = Path(tmp)
            (home / '.omlx').mkdir(parents=True)
            (home / '.omlx/admin_api_key').write_text('k')
            (home / '.omlx/admin_api_key').chmod(0o600)
            receipt = self._run_main(home, backend.url)
        self.assertEqual(receipt['service']['status'], 'REACHABLE_NOT_FUNCTIONALLY_VERIFIED')
        self.assertEqual(receipt['service']['http_status'], 200)

    def test_a_missing_key_reports_auth_required_not_unreachable(self):
        """⚠⚠⚥⚠▣ **⚠ 本机没配凭据 ⇒ 「要凭据」，不是「不在」**。"""
        with tempfile.TemporaryDirectory() as tmp, _Backend(require_key='k') as backend:
            receipt = self._run_main(Path(tmp), backend.url)
        self.assertEqual(receipt['service']['status'], 'REACHABLE_AUTH_REQUIRED')
        self.assertEqual(receipt['service']['auth']['outcome'], 'NO_KEY_AVAILABLE')

    def test_a_rejected_key_is_reported_as_key_rejected(self):
        """⚠⚠⚥ **⚠ 有 key 却被拒 ⇒ 那是【该轮换了】，不是【服务挂了】**。"""
        with tempfile.TemporaryDirectory() as tmp, _Backend(require_key='right') as backend:
            home = Path(tmp)
            (home / '.omlx').mkdir(parents=True)
            (home / '.omlx/admin_api_key').write_text('stale')
            (home / '.omlx/admin_api_key').chmod(0o600)
            receipt = self._run_main(home, backend.url)
        self.assertEqual(receipt['service']['status'], 'REACHABLE_AUTH_REJECTED')
        self.assertEqual(receipt['service']['auth']['outcome'], 'KEY_REJECTED')

    def test_the_receipt_carries_the_per_machine_node_id(self):
        """⚠⚠⚥⚠▣ **⚠ 回执不许再写死一个 id**（⚠ 那就是串机）。"""
        with tempfile.TemporaryDirectory() as tmp, _Backend() as backend:
            receipt = self._run_main(Path(tmp), backend.url,
                                     env={'WORK_AGENT_NODE_ID': 'unit-studio-01'})
        self.assertEqual(receipt['node_id'], 'unit-studio-01')
        self.assertEqual(receipt['identity']['node_id_state'], 'PROVEN')

    def test_a_declared_node_id_is_flagged_as_a_conflict(self):
        """⚠⚠⚥ **⚠ 声明的 id ＋ 主机名对不上 ⇒ 要提示【多台机会共用这个 id】**。"""
        with tempfile.TemporaryDirectory() as tmp, _Backend() as backend:
            receipt = self._run_main(Path(tmp), backend.url)
        identity = receipt['identity']
        self.assertEqual(identity['node_id_state'], 'DECLARED')
        self.assertTrue(identity['node_id_conflict'])

    def test_the_receipt_never_carries_the_key(self):
        """⚠⚠⚥⚠▣ **⚠ 回执里不许出现密钥**（⚠ 它会被汇总、会被外发）。"""
        with tempfile.TemporaryDirectory() as tmp, _Backend(require_key='k') as backend:
            home = Path(tmp)
            (home / '.omlx').mkdir(parents=True)
            (home / '.omlx/admin_api_key').write_text('super-secret-key')
            (home / '.omlx/admin_api_key').chmod(0o600)
            receipt = self._run_main(home, backend.url)
        self.assertNotIn('super-secret-key', json.dumps(receipt))


if __name__ == '__main__':
    unittest.main()
