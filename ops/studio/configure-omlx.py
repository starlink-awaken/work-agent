#!/usr/bin/env python3
"""Configure only reviewed oMLX fields; never export native credentials."""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from studio_config import resolve_port


def selected_port(data: dict, explicit: int | None = None, config_path: Path | None = None) -> int:
    return resolve_port(explicit, data.get('server', {}).get('port'), config_path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--default-model', default='Qwen3.6-27B-MLX-4bit')
    parser.add_argument('--extra-model-dir', action='append', default=[])
    parser.add_argument('--port', type=int)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    home = Path.home()
    extra_dirs = [Path(value).expanduser().resolve() for value in args.extra_model_dir]
    if any(not directory.is_dir() or ',' in str(directory) for directory in extra_dirs):
        raise SystemExit('Additional model directories must exist and cannot contain commas')
    model_dirs = list(dict.fromkeys([home / '.local/share/work-agent/models', *extra_dirs]))
    path = home / '.omlx/settings.json'
    if not path.is_file():
        raise SystemExit('Initialize the verified oMLX CLI before configuring it')
    data = json.loads(path.read_text())
    port = selected_port(data, args.port, args.config)
    cors = data.get('server', {}).get('cors_origins',
            [f'http://127.0.0.1:{port}', f'http://localhost:{port}'])
    managed = {
        'server': {'host': '127.0.0.1', 'port': port, 'auto_start_on_launch': False,
                   'cors_origins': cors},
        'model': {'model_dirs': list(map(str, model_dirs)), 'model_fallback': False},
        'scheduler': {'max_concurrent_requests': 2},
        'memory': {'prefill_memory_guard': True, 'memory_guard_tier': 'custom',
                   'memory_guard_custom_ceiling_gb': 48.0},
        'network': {'http_proxy': 'http://127.0.0.1:7890', 'https_proxy': 'http://127.0.0.1:7890',
                    'no_proxy': 'localhost,127.0.0.1,::1,.local,.ts.net'},
        'ui': {'language': 'zh'},
    }
    previous = {section: {key: data.get(section, {}).get(key) for key in fields}
                for section, fields in managed.items()}
    state = home / 'Library/Application Support/WorkAgent/backups'
    state.mkdir(parents=True, exist_ok=True)
    state.chmod(0o700)
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    backup = state / f'omlx-managed-fields-{stamp}.json'
    backup.write_text(json.dumps(previous, indent=2) + '\n')
    backup.chmod(0o600)
    for section, fields in managed.items():
        data.setdefault(section, {}).update(fields)
    temporary = path.with_suffix('.pending')
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temporary.chmod(0o600)
    temporary.replace(path)
    path.parent.chmod(0o700)
    model_path = path.parent / 'model_settings.json'
    model_settings = json.loads(model_path.read_text()) if model_path.exists() else {'version': 1, 'models': {}}
    models = model_settings.setdefault('models', {})
    for settings in models.values():
        settings['is_default'] = False
    models.setdefault(args.default_model, {}).update({
        'is_default': True, 'is_pinned': False, 'is_hidden': False,
        'max_context_window': 16384, 'max_tokens': 4096,
        'chat_template_kwargs': {'enable_thinking': False}, 'trust_remote_code': False,
    })
    models.setdefault('Qwen3-0.6B-4bit', {}).update({'is_default': False, 'is_hidden': True})
    model_path.write_text(json.dumps(model_settings, ensure_ascii=False, indent=2) + '\n')
    model_path.chmod(0o600)
    print('OMLX_CONFIGURED: loopback, strict CORS, no silent model fallback, concurrency 2, ceiling 48GB')


if __name__ == '__main__':
    main()
