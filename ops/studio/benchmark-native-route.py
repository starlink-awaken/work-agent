#!/usr/bin/env python3
"""Studio 原生路由候选；默认只检查，真实推理必须显式 --inference。

不建立SSH、不读取生产配置、不启动生产composition。backend-uds由调用方管理。
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import hashlib
import importlib
import importlib.metadata
import importlib.util
import json
import logging
import math
import os
import re
import stat
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

# ⚠⚠⚥⚠▣ **§5.119：子进程走【共享实现】**（⚠ `scripts/_bounded_read.py`）
#   ⚠ **为什么这个文件能用共享实现**（⚠ 而 `ops/studio/` 里别的文件不能）：
#   ⚠ **它必须从仓里跑** —— ⚠ 它读 `parents[2] / 'tests/…'`
#   ⇒ ⇒ ⚠ **⇒ 它离不开这个仓** ⇒ ⇒ ⚠ **⇒ 可以 import 仓里的那一份**
#   ⚠ ⚠⚥ **⇒ 共享实现唯一一份字节**（⚠ **不在这里复制一份**）
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
import _bounded_read as _br

# asyncio.timeout() 自 Python 3.11 引入。低于该版本时不做降级：早失败并说明原因，
# 否则每个流都会落进兜底分支报 STREAM_FAILED，产出看似正常的错误基准。
if sys.version_info < (3, 11):
    raise RuntimeError(
        'benchmark-native-route 需要 Python 3.11+（依赖 asyncio.timeout）；当前 '
        + '.'.join(str(part) for part in sys.version_info[:3])
        + '。请按 ops/studio/README.md 记录的 3.13 依赖环境运行。'
    )

BACKEND = 'studio-bench-backend'
PLACEMENT = 'studio-bench-placement'
NODE = 'ai-infer-01'
ALIAS = 'studio-bench'
PUBLIC_PROMPT = 'Describe three practical benefits of a local calculator in three short English sentences.'
DEPENDENCIES = ('httpx', 'fastapi', 'uvicorn', 'anyio', 'pydantic')
CLEANUP_BUDGET_SECONDS = 2.0


class SafeFailure(Exception):
    """只携带固定错误码；不复述原始异常、请求或响应。"""

    def __init__(self, code: str, *, evidence: dict | None = None):
        super().__init__(code)
        self.evidence = {} if evidence is None else evidence


@dataclass(frozen=True)
class Config:
    workspace: Path
    model: str = 'Qwen3.6-27B-MLX-4bit'
    max_tokens: int = 64
    timeout: float = 60.0
    backend_uds: Path | None = None
    expected_source_digest: str | None = None
    memory_available_gib: float | None = None
    memory_observed_at: str | None = None


def validate_config(config: Config, *, inference: bool = False, require_socket: bool = True) -> None:
    if not config.workspace.is_absolute() or not re.fullmatch(r'[A-Za-z0-9._/-]{1,200}', config.model):
        raise SafeFailure('CONFIG_INVALID')
    if type(config.max_tokens) is not int or not 1 <= config.max_tokens <= 128:
        raise SafeFailure('TOKEN_BUDGET_INVALID')
    if not math.isfinite(config.timeout) or not 0 < config.timeout <= 120:
        raise SafeFailure('TIMEOUT_INVALID')
    if not inference:
        return
    if not config.expected_source_digest or not re.fullmatch(r'[0-9a-f]{64}', config.expected_source_digest):
        raise SafeFailure('SOURCE_PIN_REQUIRED')
    _memory_admission(config)
    if require_socket:
        path = config.backend_uds
        if path is None or not path.is_absolute() or path.is_symlink():
            raise SafeFailure('BACKEND_UDS_REQUIRED')
        try:
            info = path.stat()
            parent = path.parent.stat()
        except OSError:
            raise SafeFailure('BACKEND_UDS_MISSING') from None
        if not stat.S_ISSOCK(info.st_mode) or info.st_uid != os.getuid():
            raise SafeFailure('BACKEND_UDS_INVALID')
        if parent.st_uid != os.getuid() or stat.S_IMODE(parent.st_mode) != 0o700:
            raise SafeFailure('BACKEND_UDS_PARENT_NOT_PRIVATE')


def _memory_admission(config: Config) -> None:
    value = config.memory_available_gib
    if value is None or isinstance(value, bool) or not math.isfinite(value) or not 12 <= value <= 64:
        raise SafeFailure('MEMORY_PREFLIGHT_REQUIRED')
    try:
        observed = dt.datetime.fromisoformat((config.memory_observed_at or '').replace('Z', '+00:00'))
        if observed.utcoffset() is None:
            raise ValueError
        age = (dt.datetime.now(dt.timezone.utc) - observed).total_seconds()
        if not -10 <= age <= 300:
            raise ValueError
    except (TypeError, ValueError):
        raise SafeFailure('MEMORY_PREFLIGHT_STALE') from None


def load_prerequisites(path: Path | None) -> dict:
    """核对WP-301依赖收据绑定；不代替Broker准入或验证收据签发权。"""
    try:
        if path is None:
            raise ValueError
        data = json.loads(path.read_text())
        if data.get('task_id') != 'WP-301' or set(data['dependencies']) != {'HW-P0', 'WP-008'}:
            raise ValueError
        result = {}
        for task, binding in data['dependencies'].items():
            target = Path(binding['path'])
            if not target.is_absolute() or not target.is_file():
                raise ValueError
            raw = target.read_bytes()
            if hashlib.sha256(raw).hexdigest() != binding['sha256']:
                raise ValueError
            item = json.loads(raw)
            fields = {'source', 'observed_at', 'code_sha', 'scope', 'evidence', 'expiry', 'outcome'}
            if not fields.issubset(item) or item['scope'].get('task_id') != task:
                raise ValueError
            if item['outcome'] != 'VERIFIED_PASS' or not all(item[key] for key in ['source', 'code_sha', 'evidence']):
                raise ValueError
            observed = dt.datetime.fromisoformat(item['observed_at'].replace('Z', '+00:00'))
            expiry = dt.datetime.fromisoformat(item['expiry'].replace('Z', '+00:00'))
            now = dt.datetime.now(dt.timezone.utc)
            if observed.utcoffset() is None or expiry.utcoffset() is None or not observed <= now < expiry:
                raise ValueError
            result[task] = {'sha256': binding['sha256'], 'observed_at': item['observed_at'],
                            'expiry': item['expiry'], 'outcome': item['outcome']}
        return {'task_id': 'WP-301', 'bindings_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                'dependencies': result, 'authority': 'file_contract_only_not_broker_admission'}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        raise SafeFailure('WP301_PREREQUISITE_BINDINGS_REQUIRED_OR_INVALID') from None


def source_pins(workspace: Path) -> dict:
    """HEAD与源码字节摘要并记；不把clean或pin当作运行证据。"""
    report = {}
    helper = workspace / 'bin/lib/repo_root.py'
    try:
        report['import_root_helper_sha256'] = hashlib.sha256(helper.read_bytes()).hexdigest()
    except OSError:
        raise SafeFailure('IMPORT_ROOT_HELPER_MISSING') from None
    for project, roots in {'aetherforge': ('src', 'packages/gateway/src'), 'omlxc': ('src',)}.items():
        root = workspace / 'projects' / project
        try:
            # ⚠⚠⚥ **⚠ 原本是 `subprocess.run(..., timeout=5)`** ——
            #   ⚠ **POSIX 陷阱**：⚠ 超时后 `process.wait()` ⇒ **无限等**
            #   ⚠ ⚠⚥ **⇒ 这里若挂死 ⇒ ⇒ 整个巡检挂住 ⇒ ⇒ 读数全丢**
            #   ⇒ ⇒ ✅ **⇒ 走共享实现**（⚠ `run_compat` 与 `subprocess.run` 逐项等价）
            head = _br.run_compat(['git', '-C', str(root), 'rev-parse', 'HEAD'], check=True,
                                  capture_output=True, text=True, timeout=5).stdout.strip()
            dirty = _br.run_compat(['git', '-C', str(root), 'status', '--porcelain', '--untracked-files=normal'],
                                   env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'),
                                   check=True, capture_output=True, text=True, timeout=5).stdout != ''
            digest = hashlib.sha256()
            count = 0
            for source_root in roots:
                for path in sorted((root / source_root).rglob('*.py')):
                    digest.update(str(path.relative_to(root)).encode() + b'\0')
                    digest.update(hashlib.sha256(path.read_bytes()).digest())
                    count += 1
            if not count:
                raise ValueError
            report[project] = {'head': head, 'dirty': dirty,
                               'python_source_sha256': digest.hexdigest(), 'python_files': count}
        except (OSError, ValueError, subprocess.SubprocessError):
            raise SafeFailure('SOURCE_PIN_UNAVAILABLE') from None
    report['digest'] = hashlib.sha256(json.dumps(report, sort_keys=True).encode()).hexdigest()
    return report


def load_native(workspace: Path) -> SimpleNamespace:
    """只从指定检出导入；.pth预载其他副本时拒绝，不静默替换。"""
    if sys.version_info[:2] != (3, 13):
        raise SafeFailure('PYTHON_3_13_REQUIRED')
    workspace = workspace.resolve()
    for name, module in tuple(sys.modules.items()):
        if name.split('.')[0] in {'omlxc', 'llm_gateway', 'aetherforge'}:
            origin = getattr(module, '__file__', None)
            if origin and not Path(origin).resolve().is_relative_to(workspace):
                raise SafeFailure('PRELOADED_IMPORT_ROOT_MISMATCH')
    paths = [workspace / 'projects/aetherforge/packages/gateway/src',
             workspace / 'projects/aetherforge/src', workspace / 'projects/omlxc/src']
    if not all(path.is_dir() for path in paths):
        raise SafeFailure('NATIVE_SOURCE_MISSING')
    helper_path = workspace / 'bin/lib/repo_root.py'
    try:
        spec = importlib.util.spec_from_file_location('_studio_bench_repo_root', helper_path)
        helper = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = helper
        spec.loader.exec_module(helper)
        if not callable(helper.assert_import_root) or not callable(helper.import_root_report):
            raise TypeError
        sys.path[:0] = list(map(str, paths))
        names = {
            'GatewayConfig': ('llm_gateway.gateway', 'GatewayConfig'),
            'GatewayRequest': ('llm_gateway.gateway', 'GatewayRequest'),
            'ModelGateway': ('llm_gateway.gateway', 'ModelGateway'),
            'ModelRegistry': ('llm_gateway.registry', 'ModelRegistry'),
            'ModelScheduler': ('llm_gateway.scheduler', 'ModelScheduler'),
            'OmlxcClient': ('llm_gateway.omlxc_client', 'OmlxcClient'),
            'OmlxAppAdapter': ('omlxc.adapters.omlx_app', 'OmlxAppAdapter'),
            'DataPlaneOrchestrator': ('omlxc.dataplane.orchestrator', 'DataPlaneOrchestrator'),
            'AdapterRegistry': ('omlxc.dataplane.registry', 'AdapterRegistry'),
            'AdapterBinding': ('omlxc.dataplane.models', 'AdapterBinding'),
            'CapacityCoordinator': ('omlxc.dataplane.capacity', 'CapacityCoordinator'),
            'RoutePlanner': ('omlxc.scheduler', 'RoutePlanner'),
            'default_policies': ('omlxc.scheduler', 'default_policies'),
            'PlacementSnapshot': ('omlxc.scheduler', 'PlacementSnapshot'),
            'ProductionInferenceService': ('omlxc.daemon.composition', 'ProductionInferenceService'),
            'DaemonServer': ('omlxc.daemon.server', 'DaemonServer'),
            'create_app': ('omlxc.api', 'create_app'),
        }
        result = {key: getattr(importlib.import_module(module), attribute)
                  for key, (module, attribute) in names.items()}
        imports = []
        for name, module in sorted(sys.modules.items()):
            if name.split('.')[0] in {'omlxc', 'llm_gateway', 'aetherforge'}:
                origin = getattr(module, '__file__', None)
                helper.assert_import_root(origin, root=workspace)
                imports.append({'module': name, **helper.import_root_report(origin, root=workspace)})
        result['httpx'] = importlib.import_module('httpx')
        result['dependencies'] = {name: importlib.metadata.version(name) for name in DEPENDENCIES}
        result['import_roots'] = imports
        result['interpreter'] = {'executable': sys.executable, 'resolved': str(Path(sys.executable).resolve()),
                                 'version': sys.version.split()[0], 'prefix': sys.prefix}
        return SimpleNamespace(**result)
    except SafeFailure:
        raise
    except Exception:  # noqa: BLE001 - 原生异常可能包含请求数据，只在此边界转换固定失败码。
        raise SafeFailure('NATIVE_IMPORT_OR_API_CONTRACT_FAILED') from None


async def bounded_cleanup(close, *, budget: float) -> dict:
    """有限等待关闭；超时请求取消，记录未知状态，不无限等待取消完成。"""
    if not math.isfinite(budget) or not 0 < budget <= CLEANUP_BUDGET_SECONDS:
        raise SafeFailure('CLEANUP_BUDGET_INVALID')
    started = time.monotonic()
    result = {'budget_s': budget, 'outcome': 'NOT_REQUIRED', 'cancellation_requested': False}
    if close is None:
        return dict(result, elapsed_ms=0.0)
    try:
        task = asyncio.create_task(close())
    except Exception:  # noqa: BLE001 - 关闭调用自身的异常也不复述原文。
        return dict(result, outcome='FAILED', error_code='CLEANUP_FAILED',
                    elapsed_ms=round((time.monotonic() - started) * 1000, 3))
    try:
        done, _ = await asyncio.wait({task}, timeout=budget)
    except asyncio.CancelledError:
        task.cancel()
        task.add_done_callback(lambda item: None if item.cancelled() else item.exception())
        raise
    if not done:
        task.cancel()
        task.add_done_callback(lambda item: None if item.cancelled() else item.exception())
        result.update(outcome='TIMEOUT', error_code='CLEANUP_TIMEOUT', cancellation_requested=True,
                      settled=task.done())
    else:
        try:
            task.result()
            result.update(outcome='COMPLETE', settled=True)
        except (asyncio.CancelledError, Exception):  # noqa: BLE001 - 所有正常关闭异常仅输出固定码。
            result.update(outcome='FAILED', error_code='CLEANUP_FAILED', settled=True)
    return dict(result, elapsed_ms=round((time.monotonic() - started) * 1000, 3))


async def measure_stream(stream, *, timeout: float, admitted_at: float | None = None,
                         cleanup_timeout: float = CLEANUP_BUDGET_SECONDS) -> dict:
    started = time.monotonic() if admitted_at is None else admitted_at
    first = None
    events = 0
    characters = 0
    digest = hashlib.sha256()
    tokens = None
    usage_status = 'usage_absent'
    finish = None
    failure = None
    try:
        async with asyncio.timeout(timeout):
            async for chunk in stream:
                if chunk.placement != PLACEMENT or chunk.backend != BACKEND:
                    raise SafeFailure('ROUTE_METADATA_MISMATCH')
                content = chunk.content
                if content:
                    events += 1
                    characters += len(content)
                    digest.update(content.encode())
                    if first is None:
                        first = time.monotonic()
                if chunk.usage is not None:
                    value = chunk.usage.get('completion_tokens')
                    if value is not None and (type(value) is not int or value < 0):
                        raise SafeFailure('USAGE_INVALID')
                    tokens = value if value else None
                    usage_status = ('normalized_positive_reasoning_details_unavailable' if value
                                    else 'missing_or_zero_indistinguishable')
                if chunk.finish_reason is not None:
                    finish = chunk.finish_reason
    except (asyncio.CancelledError, SafeFailure) as error:
        failure = error
    except TimeoutError:
        failure = SafeFailure('REQUEST_TIMEOUT')
    except Exception:  # noqa: BLE001 - 不向报告复述原生异常或流正文；所有异常均失败。
        failure = SafeFailure('STREAM_FAILED')
    stream_ended = time.monotonic()
    if failure is None and (first is None or finish != 'stop'):
        failure = SafeFailure('STREAM_INCOMPLETE_OR_OUTPUT_LIMIT')
    cleanup = await bounded_cleanup(getattr(stream, 'aclose', None), budget=cleanup_timeout)
    ended = time.monotonic()
    timing = {'stream_budget_s': timeout, 'stream_elapsed_ms': round((stream_ended - started) * 1000, 3),
              'cleanup': cleanup, 'end_to_end_ms': round((ended - started) * 1000, 3)}
    if failure is not None:
        if isinstance(failure, SafeFailure):
            failure.evidence.update(timing)
        raise failure from None
    if cleanup['outcome'] not in {'COMPLETE', 'NOT_REQUIRED'}:
        code = 'STREAM_CLEANUP_TIMEOUT' if cleanup['outcome'] == 'TIMEOUT' else 'STREAM_CLEANUP_FAILED'
        raise SafeFailure(code, evidence=timing)
    return {'ttft_ms': round((first - started) * 1000, 3),
            **timing,
            'completion_tokens': tokens, 'content_events': events, 'content_characters': characters,
            'completion_usage_status': usage_status,
            'content_sha256': digest.hexdigest(), 'finish_reason': finish,
            'decode_tok_s_estimate': None,
            'e2e_completion_tok_s': round(tokens / (ended - started), 3)
            if tokens is not None and ended > started else None,
            'backend_queue_ms': None, 'backend_prefill_ms': None,
            'timing_scope': 'TTFT计首个非空content(含空白)；e2e completion rate含等待/reasoning/传输/有界清理；decode未知；流预算不等于完整调用硬截止'}


class NativeRoute:
    """一次候选会话，唯一placement；只有既有模型已载入才发请求。"""
    def __init__(self, config: Config, native: SimpleNamespace, adapter, temporary_root: Path):
        self.config, self.n, self.adapter = config, native, adapter
        self.root = temporary_root
        self.server = None
        self.client = None
        self.gateway = None
        self.snapshot = None
        self.results = []
        self.requests_started = 0
        self.discovery = None
        self.gate = asyncio.Semaphore(2)
        self.cleanup_timeout = CLEANUP_BUDGET_SECONDS
        self.cleanup_results = []

    async def refresh(self):
        _memory_admission(self.config)
        try:
            async with asyncio.timeout(min(self.config.timeout, 15)):
                discovery = await self.adapter.discover()
                models = await self.adapter.list_models()
        except Exception:  # noqa: BLE001 - discover第三方合同异常也必须阻断且不能复述响应。
            raise SafeFailure('DISCOVERY_FAILED') from None
        target = next((item for item in models if item.id == self.config.model), None)
        if not discovery.reachable or not discovery.compatible or target is None or target.loaded is not True:
            raise SafeFailure('EXACT_MODEL_NOT_DISCOVERED_LOADED')
        age = (dt.datetime.now(dt.timezone.utc) - discovery.observed_at).total_seconds()
        if not -10 <= age <= 30:
            raise SafeFailure('DISCOVERY_STALE')
        self.discovery = {'observed_at': discovery.observed_at.isoformat(),
                          'protocol_version': discovery.protocol_version, 'exact_model_loaded': True,
                          'generation_readiness': 'state_only_not_generation_test'}
        self.snapshot = self.n.PlacementSnapshot(
            placement_id=PLACEMENT, model_id=self.config.model, backend_id=BACKEND,
            backend_model_id=self.config.model, node_id=NODE, fresh=True, available=True,
            authorized=True, capabilities=frozenset({'chat', 'streaming'}),
            context_limit=min(target.context_limit or 16384, 16384), memory_admitted=True,
            loaded=True, ttft_ms=None, throughput_tps=None, queue_depth=None, error_rate=None,
            network_cost_ms=None, affinity=None, available_concurrency=2, local=True,
            security_allowed=True, max_concurrency=2)

    async def __aenter__(self):
        try:
            await self.refresh()
            n = self.n
            capacity = n.CapacityCoordinator(global_limit=2, per_node=2, per_backend=2, per_placement=2)
            orchestrator = n.DataPlaneOrchestrator(
                planner=n.RoutePlanner(n.default_policies()), snapshot_provider=lambda: (self.snapshot,),
                registry=n.AdapterRegistry((n.AdapterBinding(BACKEND, self.adapter),)), capacity=capacity,
                loader=None, load_target=None, telemetry=None)
            service = n.ProductionInferenceService(orchestrator, (self.config.model,))
            app = n.create_app(inference=service)
            self.server = n.DaemonServer(app, socket_path=self.root / 'route.sock', startup_timeout=5)
            await self.server.start()
            self.client = n.OmlxcClient(socket_path=self.root / 'route.sock')
            self.registry = n.ModelRegistry()
            config = n.GatewayConfig(omlxc_mode='active', aliases={ALIAS: self.config.model},
                                    model_ports={}, model_sizes={}, lmstudio_fallback={}, ollama_fallback={},
                                    fallback_chain=[], vision_fallback_chain=[], complexity_chains={},
                                    background_tasks_enabled=False)
            self.gateway = n.ModelGateway(self.registry, n.ModelScheduler(self.registry), config,
                                          omlxc_client=self.client)
            if self.registry.provider_names():
                raise SafeFailure('CLOUD_REGISTRY_NOT_EMPTY')
            return self
        except BaseException:
            await self.__aexit__(*sys.exc_info())
            raise

    async def __aexit__(self, _kind, error, _traceback):
        for name, resource, method in [('client', self.client, 'aclose'),
                                       ('server', self.server, 'stop'), ('adapter', self.adapter, 'aclose')]:
            if resource is not None:
                result = await bounded_cleanup(getattr(resource, method), budget=self.cleanup_timeout)
                self.cleanup_results.append({'resource': name, **result})
        if isinstance(error, SafeFailure):
            error.evidence['resource_cleanup'] = self.cleanup_results
        if error is None and any(item['outcome'] != 'COMPLETE' for item in self.cleanup_results):
            raise SafeFailure('ROUTE_CLEANUP_FAILED', evidence={'resource_cleanup': self.cleanup_results})

    async def request(self, label: str) -> dict:
        if label not in {'warm', 'single', 'pair_a', 'pair_b'}:
            raise SafeFailure('REQUEST_LABEL_INVALID')
        scheduled = time.monotonic()
        async with self.gate:
            admitted = time.monotonic()
            self.requests_started += 1
            request = self.n.GatewayRequest(
                messages=[{'role': 'user', 'content': PUBLIC_PROMPT}], model=ALIAS,
                max_tokens=self.config.max_tokens, timeout=self.config.timeout, temperature=0.0,
                routing_mode='local')
            try:
                row = await measure_stream(self.gateway.generate_stream(request), timeout=self.config.timeout,
                                           admitted_at=admitted)
                row.update({'label': label, 'outcome': 'OBSERVED',
                            'client_queue_ms': round((admitted - scheduled) * 1000, 3)})
                self.results.append(row)
                return row
            except SafeFailure as error:
                self.results.append({'label': label, 'outcome': 'FAILED', 'error_code': str(error),
                                     'failure_evidence': error.evidence})
                raise


async def run_budget(route: NativeRoute, config: Config) -> list[dict]:
    del config
    for stage in [('warm',), ('single',), ('pair_a', 'pair_b')]:
        await route.refresh()
        rows = await asyncio.gather(*(route.request(label) for label in stage), return_exceptions=True)
        if any(isinstance(row, BaseException) for row in rows):
            raise SafeFailure('BOUNDED_STAGE_FAILED')
    return route.results


def receipt(config: Config, pins: dict | None, evidence: dict, outcome: str) -> dict:
    now = dt.datetime.now(dt.timezone.utc)
    return {'source': 'work-agent/ops/studio/benchmark-native-route.py', 'observed_at': now.isoformat(),
            'code_sha': {'runner': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), 'native': pins},
            'scope': {'candidate_only': True, 'production_admission': False,
                      'task_id': 'WP-301', 'required_dependencies': ['HW-P0', 'WP-008'],
                      'routing_mode': 'local', 'model': config.model, 'placement': PLACEMENT,
                      'request_budget': {'warm': 1, 'single': 1, 'pair': 2},
                      'max_tokens': config.max_tokens, 'timeout_s': config.timeout,
                      'timeout_s_definition': '流读取预算；不是完整调用硬截止',
                      'stream_cleanup_budget_s': CLEANUP_BUDGET_SECONDS,
                      'resource_cleanup_budget_s_each': CLEANUP_BUDGET_SECONDS,
                      'all_concurrency_limits': 2, 'TCP_listeners': 0, 'cloud_providers_registered': 0,
                      'memory_preflight': {'source': 'caller_supplied_not_measured_by_runner',
                                           'available_gib': config.memory_available_gib,
                                           'observed_at': config.memory_observed_at},
                      'claims_excluded': ['完整ABI', 'P95', 'GateC', '生产部署', '冷启动', '功耗', '远端取消已终止解码']},
            'evidence': evidence, 'expiry': (now + dt.timedelta(hours=1)).isoformat(), 'outcome': outcome}


async def live(config: Config, native: SimpleNamespace) -> tuple[list[dict], dict | None, list[dict]]:
    adapter = native.OmlxAppAdapter(
        backend_id=BACKEND, base_url='http://127.0.0.1:18080', probe_model_id=config.model,
        generation_probe=False, transport=native.httpx.AsyncHTTPTransport(uds=str(config.backend_uds)))
    with tempfile.TemporaryDirectory(prefix='w34-', dir='/private/tmp') as name:
        route = NativeRoute(config, native, adapter, Path(name))
        failure = None
        try:
            async with route:
                await run_budget(route, config)
        except SafeFailure as error:
            failure = {'error_code': str(error), 'failure_evidence': error.evidence}
        except Exception:  # noqa: BLE001 - 保留已完成计时，异常正文不进入回执。
            failure = {'error_code': 'BOUNDED_RUN_FAILED'}
        return route.results, failure, route.cleanup_results


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check-only', action='store_true')
    mode.add_argument('--inference', action='store_true')
    parser.add_argument('--fixture-tests', action='store_true', help='check-only时运行公开合成unittest')
    parser.add_argument('--backend-uds', type=Path)
    parser.add_argument('--model', default=Config.__dataclass_fields__['model'].default)
    parser.add_argument('--max-tokens', type=int, default=64)
    parser.add_argument('--timeout', type=float, default=60)
    parser.add_argument('--expected-source-digest')
    parser.add_argument('--prerequisite-bindings', type=Path,
                        help='WP-301的HW-P0/WP-008七字段receipt路径与SHA绑定；只核文件合同')
    parser.add_argument('--memory-available-gib', type=float)
    parser.add_argument('--memory-observed-at')
    args = parser.parse_args(argv)
    config = Config(workspace=args.workspace, model=args.model, max_tokens=args.max_tokens,
                    timeout=args.timeout, backend_uds=args.backend_uds,
                    expected_source_digest=args.expected_source_digest,
                    memory_available_gib=args.memory_available_gib, memory_observed_at=args.memory_observed_at)
    pins = None
    evidence = {'inference_started': False, 'SSH_started': False}
    old_logging = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        validate_config(config, inference=args.inference)
        if args.inference:
            evidence['prerequisite_bindings'] = load_prerequisites(args.prerequisite_bindings)
        pins = source_pins(config.workspace)
        if config.expected_source_digest is not None and config.expected_source_digest != pins['digest']:
            raise SafeFailure('SOURCE_PIN_MISMATCH')
        native = load_native(config.workspace)
        if source_pins(config.workspace) != pins:
            raise SafeFailure('SOURCE_CHANGED_DURING_IMPORT')
        evidence.update({'interpreter': native.interpreter, 'dependencies': native.dependencies,
                         'import_roots': native.import_roots})
        if args.fixture_tests:
            if args.inference:
                raise SafeFailure('FIXTURES_AND_LIVE_MUST_BE_SEPARATE')
            tests = Path(__file__).resolve().parents[2] / 'tests/test_studio_native_benchmark.py'
            environment = dict(os.environ, STUDIO_BENCH_WORKSPACE=str(config.workspace))
            # ⚠⚠⚥ **⚠ 原本是 `subprocess.run(..., timeout=60)`**（⚠ POSIX 陷阱）
            #   ⇒ ⇒ ✅ **⇒ 走共享实现**（⚠ 语义等价 · ⚠ 超时照抛 `TimeoutExpired`）
            result = _br.run_compat([sys.executable, '-B', str(tests)], env=environment,
                                    capture_output=True, timeout=60, check=False)
            evidence['fixtures'] = {'exit_code': result.returncode,
                                    'output_sha256': hashlib.sha256(result.stdout + result.stderr).hexdigest()}
            if result.returncode:
                raise SafeFailure('FIXTURE_TESTS_FAILED')
        outcome = 'CHECK_ONLY_READY_INFERENCE_NOT_RUN'
        if args.inference:
            evidence['inference_started'] = True
            rows, failure, cleanup = asyncio.run(live(config, native))
            evidence['requests'] = rows
            evidence['resource_cleanup'] = cleanup
            if failure:
                evidence.update(failure)
                raise SafeFailure('BOUNDED_RUN_FAILED')
            outcome = 'CANDIDATE_SMOKE_OBSERVED_NOT_ACCEPTANCE'
        print(json.dumps(receipt(config, pins, evidence, outcome), ensure_ascii=False, indent=2))
        return 0
    except Exception as error:  # noqa: BLE001 - CLI隐私边界：未知异常只输出固定码。
        evidence['error_code'] = str(error) if isinstance(error, SafeFailure) else 'CANDIDATE_INTERNAL_ERROR'
        print(json.dumps(receipt(config, pins, evidence, 'CANDIDATE_BLOCKED_OR_FAILED'),
                         ensure_ascii=False, indent=2))
        return 2
    finally:
        logging.disable(old_logging)


if __name__ == '__main__':
    sys.dont_write_bytecode = True
    raise SystemExit(main())
