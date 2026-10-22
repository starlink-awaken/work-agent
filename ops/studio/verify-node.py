#!/usr/bin/env python3
"""Bounded physical-backend checks on synthetic data; no production-value claim."""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import time
import urllib.error
import urllib.request
from pathlib import Path
from studio_config import base_url, declared_port, loopback_url

BASE = None
MODEL = 'Qwen3.6-27B-MLX-4bit'


def selected_base(explicit: str | None = None, config_path: Path | None = None) -> str:
    return loopback_url(explicit) if explicit is not None else base_url(declared_port(config_path))


def request(path: str, payload: dict | None = None, timeout: int = 180) -> tuple[dict, float]:
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request((BASE or selected_base()) + path, data=data,
                                 headers={'Content-Type': 'application/json'})
    start = time.monotonic()
    with opener.open(req, timeout=timeout) as response:
        return json.loads(response.read()), round(time.monotonic() - start, 3)


def generate(prompt: str, model: str = MODEL) -> dict:
    data, seconds = request('/v1/chat/completions', {
        'model': model, 'messages': [{'role': 'user', 'content': prompt}],
        'temperature': 0, 'max_tokens': 64,
        'chat_template_kwargs': {'enable_thinking': False},
    })
    text = data['choices'][0]['message'].get('content', '').strip()
    return {'text': text, 'seconds': seconds, 'usage': data.get('usage'), 'model': data.get('model')}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', default=MODEL)
    parser.add_argument('--base-url')
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    model = args.model
    global BASE
    BASE = selected_base(args.base_url, args.config)
    report: dict = {'schema': 'work-agent.physical-check/v1',
                    'observed_at': dt.datetime.now(dt.timezone.utc).isoformat(),
                    'model': model, 'scope': 'synthetic physical backend only; no gateway or business acceptance',
                    'checks': {}}
    code = 0
    try:
        models, _ = request('/v1/models', timeout=10)
        ids = [model['id'] for model in models['data']]
        report['checks']['catalog'] = {'models': ids, 'pass': model in ids}
        arithmetic = generate('What is 2+2? Answer with exactly one digit and nothing else.', model)
        arithmetic['pass'] = arithmetic['text'] == '4'
        report['checks']['arithmetic'] = arithmetic
        chinese = generate('请只回复两个汉字：就绪', model)
        chinese['pass'] = chinese['text'] == '就绪'
        report['checks']['chinese'] = chinese
        structured = generate('Return only this JSON object, without markdown: {"ready":true}', model)
        try:
            structured['pass'] = json.loads(structured['text']) == {'ready': True}
        except ValueError:
            structured['pass'] = False
        report['checks']['json'] = structured
        try:
            request('/v1/chat/completions', {'model': 'SYNTHETIC_NONEXISTENT_MODEL',
                    'messages': [{'role': 'user', 'content': 'test'}], 'max_tokens': 1}, timeout=10)
            missing = {'pass': False, 'status': 200}
        except urllib.error.HTTPError as error:
            missing = {'pass': error.code in {400, 404}, 'status': error.code}
        report['checks']['unknown_model_rejected'] = missing
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        payload = {'model': model, 'messages': [{'role': 'user', 'content': 'Reply only OK.'}],
                   'stream': True, 'max_tokens': 16, 'temperature': 0,
                   'chat_template_kwargs': {'enable_thinking': False}}
        req = urllib.request.Request((BASE or selected_base()) + '/v1/chat/completions',
                                     data=json.dumps(payload).encode(),
                                     headers={'Content-Type': 'application/json'})
        done, chunks = False, []
        started = time.monotonic()
        first = None
        with opener.open(req, timeout=180) as response:
            for raw in response:
                line = raw.decode().strip()
                if line == 'data: [DONE]':
                    done = True
                    break
                if not line.startswith('data: '):
                    continue
                event = json.loads(line[6:])
                for choice in event.get('choices', []):
                    text = choice.get('delta', {}).get('content')
                    if text:
                        if first is None:
                            first = round(time.monotonic() - started, 3)
                        chunks.append(text)
        report['checks']['sse'] = {'done': done, 'text': ''.join(chunks).strip(),
                                   'first_content_seconds': first, 'pass': done and bool(chunks)}
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(generate, 'What is 3+3? Reply only the digit.', model) for _ in range(2)]
            concurrent_results = [future.result() for future in futures]
        report['checks']['concurrency_two'] = {'results': concurrent_results,
                                              'pass': all(r['text'] == '6' for r in concurrent_results)}
        report['pass'] = all(check['pass'] for check in report['checks'].values())
        code = 0 if report['pass'] else 1
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        report['pass'] = False
        report['error'] = f'{type(error).__name__}: {error}'
        code = 1
    root = Path.home() / 'Library/Application Support/WorkAgent'
    root.mkdir(parents=True, exist_ok=True)
    output = root / 'physical-check-latest.json'
    content = json.dumps(report, ensure_ascii=False, indent=2) + '\n'
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    archive = root / f'physical-check-{stamp}.json'
    archive.write_text(content)
    archive.chmod(0o600)
    output.write_text(content)
    output.chmod(0o600)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
