#!/usr/bin/env python3
"""Install a loopback physical backend; production routing remains external."""
from __future__ import annotations

import argparse
import json
import plistlib
from pathlib import Path

from agent_support import install_agent, read_input
from studio_config import resolve_port


def selected_port(existing: dict | None, explicit: int | None = None, config_path: Path | None = None) -> int:
    old_port = None
    if existing is not None:
        argv = existing.get('ProgramArguments', [])
        if not isinstance(argv, list) or any(not isinstance(value, str) for value in argv) or argv.count('--port') != 1:
            raise ValueError('Existing backend port requires explicit review')
        index = argv.index('--port')
        try:
            old_port = int(argv[index + 1])
        except (IndexError, ValueError, TypeError):
            raise ValueError('Existing backend port requires explicit review') from None
    return resolve_port(explicit, old_port, config_path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-name', default='Qwen3.6-27B-MLX-4bit')
    parser.add_argument('--extra-model-dir', action='append', default=[])
    parser.add_argument('--engine', choices=['omlx', 'mlx-lm'], default='omlx')
    parser.add_argument('--replace', action='store_true')
    parser.add_argument('--port', type=int)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    if '/' in args.model_name or args.model_name in {'.', '..'}:
        raise SystemExit('Model name must be a single directory name')
    home = Path.home()
    extra_dirs = [Path(value).expanduser().resolve() for value in args.extra_model_dir]
    if any(not directory.is_dir() or ',' in str(directory) for directory in extra_dirs):
        raise SystemExit('Additional model directories must exist and cannot contain commas')
    if extra_dirs and args.engine != 'omlx':
        raise SystemExit('Additional model directories are supported only by oMLX')
    model = home / '.local/share/work-agent/models' / args.model_name
    if not (model / 'config.json').is_file() or not list(model.glob('*.safetensors')):
        raise SystemExit('Complete local model is required before installing backend')
    config = json.loads((model / 'config.json').read_text())
    if not config.get('model_type'):
        raise SystemExit('Model config is missing model_type')
    python = home / '.local/share/work-agent/venv/bin/python'
    logs = home / 'Library/Logs/WorkAgent'
    label = f'com.local.work-agent.studio-{args.engine}'
    path = home / 'Library/LaunchAgents' / f'{label}.plist'
    existing = plistlib.loads(read_input(path)['raw']) if path.exists() or path.is_symlink() else None
    port = selected_port(existing, args.port, args.config)
    if args.engine == 'omlx':
        executable = home / 'Applications/oMLX.app/Contents/MacOS/omlx-cli'
        if not executable.is_file():
            raise SystemExit('Verified oMLX application is required')
        model_dirs = list(dict.fromkeys([model.parent, *extra_dirs]))
        command = [str(executable), 'serve', '--model-dir', ','.join(map(str, model_dirs)),
                   '--host', '127.0.0.1', '--port', str(port),
                   '--max-concurrent-requests', '2', '--memory-guard-gb', '48',
                   '--paged-ssd-cache-max-size', '8GB', '--hot-cache-max-size', '4GB']
        environment = {'HTTP_PROXY': 'http://127.0.0.1:7890',
                       'HTTPS_PROXY': 'http://127.0.0.1:7890',
                       'NO_PROXY': 'localhost,127.0.0.1,::1,.local,.ts.net',
                       'HF_HUB_DISABLE_XET': '1', 'HF_HUB_DISABLE_TELEMETRY': '1',
                       'TOKENIZERS_PARALLELISM': 'false'}
    else:
        command = [str(python), '-m', 'mlx_lm', 'server',
                   '--model', str(model), '--host', '127.0.0.1', '--port', str(port),
                   '--allowed-origins', 'http://127.0.0.1',
                   '--decode-concurrency', '2', '--prompt-concurrency', '2',
                   '--prompt-cache-size', '2', '--max-tokens', '1024',
                   '--chat-template-args', '{"enable_thinking":false}']
        environment = {'HF_HUB_OFFLINE': '1', 'TOKENIZERS_PARALLELISM': 'false'}
    if existing is not None:
        previous_environment = existing.get('EnvironmentVariables', {})
        if not isinstance(previous_environment, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in previous_environment.items()):
            raise ValueError('Existing backend environment requires review')
        environment.update(previous_environment)
    data = {
        'Label': label,
        'ProgramArguments': command,
        'EnvironmentVariables': environment,
        'RunAtLoad': True, 'KeepAlive': {'SuccessfulExit': False}, 'ThrottleInterval': 30,
        'ExitTimeOut': 10,
        'ProcessType': 'Background',
        'StandardOutPath': str(logs / 'mlx.log'),
        'StandardErrorPath': str(logs / 'mlx.error.log'),
    }
    install_agent(data, replace=args.replace)
    print('PHYSICAL_BACKEND_INSTALLED: loopback only; not production gateway admission')


if __name__ == '__main__':
    main()
