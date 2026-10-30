"""公开合成 fixture；不使用真实 SSH/模型/生产配置。"""
from __future__ import annotations

import asyncio
import dataclasses
import datetime as dt
import importlib.util
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'ops/studio/benchmark-native-route.py'

# benchmark-native-route.py 依赖 asyncio.timeout（Python 3.11+）。
# 低于该版本时整个候选不可用：明确跳过，而不是让每个用例落到误导性的失败结论。
PYTHON_311 = sys.version_info >= (3, 11)
PY311_REASON = 'benchmark-native-route 需要 Python 3.11+（依赖 asyncio.timeout）'

# ⚠⚠⚥⚠▣ **§5.151：⚠ 这里有两处版本要求、⚠ 口径【不一样】⇒ ⇒ 不许共用一个常量**
#   ⚠ `PureContracts` 只依赖 `asyncio.timeout` ⇒ ⇒ **3.11+ 即可**（⚠ 标准库的事实）
#   ⚠ `NativeFixtures` 要走 `load_native` ⇒ ⇒ **被测脚本硬要求【严格】3.13**（⚠ `PYTHON_3_13_REQUIRED`）
#   ⇒ ⇒ **后者从被测脚本的源码推导**（⚠ 唯一实现不许复制 ⇒ ⇒ 不许在这里手写版本号）
#   ⇒ ⇒ ⚠ **原来共用 `PYTHON_311` ⇒ ⇒ 在 3.11 / 3.12 / 3.15 上它不会跳过、而是硬炸**
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from _skip_surface import runner_python_requirement  # noqa: E402  —— 版本要求的唯一真源

RUNNER_REQUIRED_PYTHON = runner_python_requirement(Path(__file__).resolve().parents[1])
PYTHON_EXACT = bool(RUNNER_REQUIRED_PYTHON) \
    and sys.version_info[:2] == RUNNER_REQUIRED_PYTHON
NATIVE_WORKSPACE = os.environ.get('STUDIO_BENCH_WORKSPACE')


def _native_prereq_missing():
    """⚠ **跳过理由要说清【缺哪一个前提】**（⚠ 不许只写一句『没选中』）。

    ⚠ **为什么**：⚠ 原来的理由是 `native fixture not selected` ⇒ ⇒ **看不出是版本不对、
    ⚠ 还是 workspace 没给** ⇒ ⇒ 照着 AGENTS.md 那条命令跑的人只会看到一个
    ⚠ `NATIVE_IMPORT_OR_API_CONTRACT_FAILED` ⇒ ⇒ **真因被吞了 ⇒ ⇒ 人只会以为自己没配好**。
    """
    missing = []
    if not PYTHON_EXACT:
        version = '.'.join(str(part) for part in (RUNNER_REQUIRED_PYTHON or ()))
        missing.append('严格 Python %s（被测脚本 `load_native` 的硬要求）' % version)
    if not NATIVE_WORKSPACE:
        missing.append('环境变量 STUDIO_BENCH_WORKSPACE 指向真实 workspace')
    return 'native fixture not selected（缺：%s）' % '、'.join(missing)



def load_runner():
    spec = importlib.util.spec_from_file_location('studio_native_benchmark', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


class CandidateExists(unittest.TestCase):
    def test_candidate_is_available(self):
        self.assertTrue(SCRIPT.is_file(), '原生基准候选尚未实现')


@unittest.skipUnless(SCRIPT.is_file(), 'candidate missing')
@unittest.skipUnless(PYTHON_311, PY311_REASON)
class PureContracts(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.m = load_runner()
        self.config = self.m.Config(workspace=Path('/unused'))

    def test_configuration_limits(self):
        self.m.validate_config(self.config)
        for field, value in [('max_tokens', 129), ('timeout', 121), ('timeout', 0), ('max_tokens', 0)]:
            with self.subTest(field=field, value=value), self.assertRaises(self.m.SafeFailure):
                self.m.validate_config(dataclasses.replace(self.config, **{field: value}))

    def test_inference_requires_fresh_memory_and_pin(self):
        with self.assertRaises(self.m.SafeFailure):
            self.m.validate_config(self.config, inference=True)
        current = dt.datetime.now(dt.timezone.utc).isoformat()
        ready = dataclasses.replace(self.config, expected_source_digest='a' * 64,
                                    memory_available_gib=16, memory_observed_at=current)
        self.m.validate_config(ready, inference=True, require_socket=False)
        with self.assertRaises(self.m.SafeFailure):
            self.m.validate_config(dataclasses.replace(ready, memory_available_gib=11), inference=True,
                                   require_socket=False)
        with self.assertRaises(self.m.SafeFailure):
            self.m.validate_config(dataclasses.replace(ready, memory_observed_at='2000-01-01T00:00:00Z'),
                                   inference=True, require_socket=False)

    def test_prerequisite_receipts_are_bound_by_task_hash_and_expiry(self):
        import hashlib
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            now = dt.datetime.now(dt.timezone.utc)
            manifest = {'task_id': 'WP-301', 'dependencies': {}}
            for task in ['HW-P0', 'WP-008']:
                receipt = {'source': 'public synthetic fixture', 'observed_at': now.isoformat(),
                           'code_sha': 'f' * 40, 'scope': {'task_id': task}, 'evidence': ['fixture'],
                           'expiry': (now + dt.timedelta(minutes=5)).isoformat(), 'outcome': 'VERIFIED_PASS'}
                path = root / (task + '.json')
                path.write_text(json.dumps(receipt))
                manifest['dependencies'][task] = {'path': str(path),
                    'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            path = root / 'bindings.json'
            path.write_text(json.dumps(manifest))
            result = self.m.load_prerequisites(path)
            self.assertEqual(set(result['dependencies']), {'HW-P0', 'WP-008'})
            manifest['dependencies']['WP-008']['sha256'] = '0' * 64
            path.write_text(json.dumps(manifest))
            with self.assertRaises(self.m.SafeFailure):
                self.m.load_prerequisites(path)
            with self.assertRaises(self.m.SafeFailure):
                self.m.load_prerequisites(None)

    async def test_visible_content_usage_and_no_body_in_result(self):
        async def stream():
            yield types.SimpleNamespace(content='', reasoning_content='hidden', usage=None,
                                        finish_reason=None, placement='studio-bench-placement', backend='studio-bench-backend')
            await asyncio.sleep(.015)
            yield types.SimpleNamespace(content='fixture-body', usage=None, finish_reason=None,
                                        placement='studio-bench-placement', backend='studio-bench-backend')
            await asyncio.sleep(.015)
            yield types.SimpleNamespace(content=' next', usage={'completion_tokens': 7}, finish_reason='stop',
                                        placement='studio-bench-placement', backend='studio-bench-backend')
        result = await self.m.measure_stream(stream(), timeout=1)
        self.assertGreater(result['ttft_ms'], 10)
        self.assertGreater(result['end_to_end_ms'] - result['ttft_ms'], 10)
        self.assertEqual(result['content_events'], 2)
        self.assertEqual(result['completion_tokens'], 7)
        self.assertIsNone(result['decode_tok_s_estimate'])
        self.assertGreater(result['e2e_completion_tok_s'], 0)
        self.assertAlmostEqual(result['e2e_completion_tok_s'],
                               7000 / result['end_to_end_ms'], delta=1)
        self.assertNotIn('fixture-body', json.dumps(result))
        self.assertNotIn('hidden', json.dumps(result))

    async def test_missing_usage_is_not_event_based_tps(self):
        async def stream():
            yield types.SimpleNamespace(content='fixture', usage=None, finish_reason='stop',
                                        placement='studio-bench-placement', backend='studio-bench-backend')
        result = await self.m.measure_stream(stream(), timeout=1)
        self.assertIsNone(result['completion_tokens'])
        self.assertIsNone(result['decode_tok_s_estimate'])
        self.assertIsNone(result['e2e_completion_tok_s'])

    async def test_incomplete_stream_timeout_and_wrong_placement_fail(self):
        async def stream(finish=None, placement='studio-bench-placement'):
            yield types.SimpleNamespace(content='fixture', usage=None, finish_reason=finish,
                                        placement=placement, backend='studio-bench-backend')
        for finish, placement in [(None, 'studio-bench-placement'), ('length', 'studio-bench-placement'),
                                  ('stop', 'other')]:
            with self.subTest(finish=finish, placement=placement), self.assertRaises(self.m.SafeFailure):
                await self.m.measure_stream(stream(finish, placement), timeout=1)
        async def hanging():
            await asyncio.sleep(.1)
            yield None
        with self.assertRaises(self.m.SafeFailure):
            await self.m.measure_stream(hanging(), timeout=.01)

    async def test_first_content_counts_whitespace(self):
        async def stream():
            yield types.SimpleNamespace(content=' ', usage=None, finish_reason=None,
                                        placement='studio-bench-placement', backend='studio-bench-backend')
            await asyncio.sleep(.04)
            yield types.SimpleNamespace(content='fixture', usage=None, finish_reason='stop',
                                        placement='studio-bench-placement', backend='studio-bench-backend')
        result = await self.m.measure_stream(stream(), timeout=1)
        self.assertEqual(result['content_events'], 2)
        self.assertLess(result['ttft_ms'], result['end_to_end_ms'] / 2)

    async def test_cleanup_has_independent_finite_budget(self):
        import time
        class SlowClose:
            def __init__(self, delayed):
                self.delayed, self.sent = delayed, False
            def __aiter__(self):
                return self
            async def __anext__(self):
                if self.sent:
                    raise StopAsyncIteration
                self.sent = True
                if self.delayed:
                    await asyncio.sleep(.1)
                return types.SimpleNamespace(content='fixture', usage=None, finish_reason='stop',
                                             placement='studio-bench-placement', backend='studio-bench-backend')
            async def aclose(self):
                await asyncio.sleep(.06)
        for delayed, expected in [(False, 'STREAM_CLEANUP_TIMEOUT'), (True, 'REQUEST_TIMEOUT')]:
            with self.subTest(delayed=delayed):
                started = time.monotonic()
                with self.assertRaises(self.m.SafeFailure) as caught:
                    await self.m.measure_stream(SlowClose(delayed), timeout=.01, cleanup_timeout=.01)
                self.assertEqual(str(caught.exception), expected)
                self.assertEqual(caught.exception.evidence['cleanup']['outcome'], 'TIMEOUT')
                self.assertLess(time.monotonic() - started, .1)
                await asyncio.sleep(0)

    async def test_cleanup_failure_preserves_primary_stream_error_without_text(self):
        class FailingClose:
            def __aiter__(self):
                return self
            async def __anext__(self):
                raise RuntimeError('public-fixture-stream-detail')
            async def aclose(self):
                raise RuntimeError('public-fixture-cleanup-detail')
        with self.assertRaises(self.m.SafeFailure) as caught:
            await self.m.measure_stream(FailingClose(), timeout=.1)
        self.assertEqual(str(caught.exception), 'STREAM_FAILED')
        self.assertEqual(caught.exception.evidence['cleanup']['outcome'], 'FAILED')
        self.assertNotIn('public-fixture', json.dumps(caught.exception.evidence))
        class Incomplete(FailingClose):
            sent = False
            async def __anext__(self):
                if self.sent:
                    raise StopAsyncIteration
                self.sent = True
                return types.SimpleNamespace(content='fixture', usage=None, finish_reason=None,
                                             placement='studio-bench-placement', backend='studio-bench-backend')
        with self.assertRaises(self.m.SafeFailure) as caught:
            await self.m.measure_stream(Incomplete(), timeout=.1)
        self.assertEqual(str(caught.exception), 'STREAM_INCOMPLETE_OR_OUTPUT_LIMIT')
        self.assertEqual(caught.exception.evidence['cleanup']['outcome'], 'FAILED')
        class SlowResource:
            async def aclose(self):
                await asyncio.sleep(.06)
        route = self.m.NativeRoute(self.config, None, SlowResource(), Path('/unused'))
        route.cleanup_timeout = .01
        route.client = FailingClose()
        primary = self.m.SafeFailure('STREAM_FAILED')
        await route.__aexit__(type(primary), primary, None)
        self.assertEqual(str(primary), 'STREAM_FAILED')
        self.assertEqual([item['outcome'] for item in route.cleanup_results], ['FAILED', 'TIMEOUT'])
        self.assertNotIn('public-fixture', json.dumps(primary.evidence))


@unittest.skipUnless(PYTHON_EXACT and NATIVE_WORKSPACE, _native_prereq_missing())
class NativeFixtures(unittest.IsolatedAsyncioTestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = load_runner()
        cls.native = cls.m.load_native(Path(os.environ['STUDIO_BENCH_WORKSPACE']))

    async def asyncSetUp(self):
        self.posts = 0
        self.active = 0
        self.maximum = 0
        self.loaded = True
        self.missing = False
        self.broken = False
        self.with_usage = True
        self.reasoning_usage = False
        self.partial_usage = False
        self.config = self.m.Config(workspace=Path(os.environ['STUDIO_BENCH_WORKSPACE']),
                                    timeout=2, max_tokens=32, memory_available_gib=16,
                                    memory_observed_at=dt.datetime.now(dt.timezone.utc).isoformat())

    def adapter(self):
        httpx = self.native.httpx
        owner = self
        class Body(httpx.AsyncByteStream):
            async def __aiter__(self):
                owner.active += 1
                owner.maximum = max(owner.maximum, owner.active)
                try:
                    if owner.reasoning_usage:
                        yield b'data: {"choices":[{"delta":{"reasoning_content":"public fixture reasoning"}}]}\n\n'
                        await asyncio.sleep(.04)
                    await asyncio.sleep(.015)
                    yield b'data: {"choices":[{"delta":{"content":"fixture "}}]}\n\n'
                    await asyncio.sleep(.015)
                    if owner.broken:
                        return
                    yield b'data: {"choices":[{"delta":{"content":"result"},"finish_reason":"stop"}]}\n\n'
                    if owner.with_usage:
                        usage = {'prompt_tokens': 9, 'completion_tokens': 7, 'total_tokens': 16}
                        if owner.reasoning_usage:
                            usage.update(completion_tokens=100, total_tokens=109,
                                         completion_tokens_details={'reasoning_tokens': 90})
                        if owner.partial_usage:
                            usage = {'prompt_tokens': 9, 'total_tokens': 9}
                        yield ('data: ' + json.dumps({'choices': [], 'usage': usage}) + '\n\n').encode()
                    yield b'data: [DONE]\n\n'
                finally:
                    owner.active -= 1
        def handler(request):
            path = request.url.path
            if path == '/api/status':
                return httpx.Response(200, json={'status': 'ok', 'version': '0.6.4'})
            if path == '/v1/models':
                return httpx.Response(200, json={'data': [] if self.missing else [{'id': self.config.model}]})
            if path == '/v1/models/status':
                return httpx.Response(200, json={'models': [{'id': self.config.model, 'loaded': self.loaded}]})
            if path == '/v1/chat/completions' and request.method == 'POST':
                self.posts += 1
                body = json.loads(request.content)
                self.assertEqual(body['model'], self.config.model)
                self.assertLessEqual(body['max_tokens'], 128)
                return httpx.Response(200, headers={'Content-Type': 'text/event-stream'}, stream=Body())
            raise AssertionError('fixture不允许该接口')
        return self.native.OmlxAppAdapter(backend_id=self.m.BACKEND, base_url='http://fixture.invalid',
                                         generation_probe=False, transport=httpx.MockTransport(handler))

    async def test_native_chain_one_warm_one_single_one_pair(self):
        with tempfile.TemporaryDirectory(prefix='w34-fixture-', dir='/private/tmp') as name:
            async with self.m.NativeRoute(self.config, self.native, self.adapter(), Path(name)) as route:
                result = await self.m.run_budget(route, self.config)
                self.assertEqual(route.registry.provider_names(), ())
                self.assertEqual(route.requests_started, 4)
        self.assertEqual(self.posts, 4)
        self.assertEqual(self.maximum, 2)
        self.assertEqual(len(result), 4)
        self.assertTrue(all(row['completion_tokens'] == 7 for row in result))
        self.assertTrue(all(row['ttft_ms'] >= 10 for row in result))
        self.assertTrue(all(row['end_to_end_ms'] - row['ttft_ms'] >= 10 for row in result))
        self.assertNotIn('fixture result', json.dumps(result))

    async def test_discovery_missing_or_unloaded_never_generates(self):
        for attr in ['missing', 'loaded']:
            self.missing = attr == 'missing'
            self.loaded = attr != 'loaded'
            with (tempfile.TemporaryDirectory(prefix='w34-fixture-', dir='/private/tmp') as name,
                  self.assertRaises(self.m.SafeFailure)):
                async with self.m.NativeRoute(self.config, self.native, self.adapter(), Path(name)):
                    self.fail('discovery failure must prevent session')
        self.assertEqual(self.posts, 0)

    async def test_backend_stream_interruption_is_failure(self):
        self.broken = True
        with tempfile.TemporaryDirectory(prefix='w34-fixture-', dir='/private/tmp') as name:
            async with self.m.NativeRoute(self.config, self.native, self.adapter(), Path(name)) as route:
                with self.assertRaises(self.m.SafeFailure):
                    await route.request('single')

    async def test_native_missing_usage_is_not_fabricated(self):
        self.with_usage = False
        with tempfile.TemporaryDirectory(prefix='w34-fixture-', dir='/private/tmp') as name:
            async with self.m.NativeRoute(self.config, self.native, self.adapter(), Path(name)) as route:
                result = await route.request('single')
        self.assertIsNone(result['completion_tokens'])
        self.assertIsNone(result['decode_tok_s_estimate'])

    async def test_native_reasoning_completion_uses_request_rate_only(self):
        self.reasoning_usage = True
        self.config = dataclasses.replace(self.config, max_tokens=128)
        with tempfile.TemporaryDirectory(prefix='w34-fixture-', dir='/private/tmp') as name:
            async with self.m.NativeRoute(self.config, self.native, self.adapter(), Path(name)) as route:
                result = await route.request('single')
        self.assertEqual(result['completion_tokens'], 100)
        self.assertIsNone(result['decode_tok_s_estimate'])
        self.assertAlmostEqual(result['e2e_completion_tok_s'],
                               100000 / result['end_to_end_ms'], delta=1)
        self.assertNotIn('public fixture reasoning', json.dumps(result))
        self.assertIn('reasoning', result['completion_usage_status'])

    async def test_native_partial_usage_zero_remains_unknown(self):
        self.partial_usage = True
        with tempfile.TemporaryDirectory(prefix='w34-fixture-', dir='/private/tmp') as name:
            async with self.m.NativeRoute(self.config, self.native, self.adapter(), Path(name)) as route:
                result = await route.request('single')
        self.assertGreater(result['content_events'], 0)
        self.assertIsNone(result['completion_tokens'])
        self.assertIsNone(result['decode_tok_s_estimate'])
        self.assertIsNone(result['e2e_completion_tok_s'])
        self.assertEqual(result['completion_usage_status'], 'missing_or_zero_indistinguishable')


if __name__ == '__main__':
    unittest.main(verbosity=2)
