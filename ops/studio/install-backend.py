#!/usr/bin/env python3
"""Install a loopback physical MLX backend; production routing remains external."""
from __future__ import annotations

import argparse
import json
import plistlib
import subprocess
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-name', default='Qwen3-14B-4bit')
    args = parser.parse_args()
    if '/' in args.model_name or args.model_name in {'.', '..'}:
        raise SystemExit('Model name must be a single directory name')
    home = Path.home()
    model = home / '.local/share/work-agent/models' / args.model_name
    if not (model / 'config.json').is_file() or not list(model.glob('*.safetensors')):
        raise SystemExit('Complete local model is required before installing backend')
    config = json.loads((model / 'config.json').read_text())
    if not config.get('model_type'):
        raise SystemExit('Model config is missing model_type')
    python = home / '.local/share/work-agent/venv/bin/python'
    logs = home / 'Library/Logs/WorkAgent'
    logs.mkdir(parents=True, exist_ok=True)
    label = 'com.local.work-agent.studio-mlx'
    path = home / 'Library/LaunchAgents' / f'{label}.plist'
    path.parent.mkdir(exist_ok=True)
    data = {
        'Label': label,
        'ProgramArguments': [str(python), '-m', 'mlx_lm', 'server',
                             '--model', str(model), '--host', '127.0.0.1', '--port', '18080',
                             '--allowed-origins', 'http://127.0.0.1',
                             '--decode-concurrency', '2', '--prompt-concurrency', '2',
                             '--prompt-cache-size', '2', '--max-tokens', '1024',
                             '--chat-template-args', '{"enable_thinking":false}'],
        'EnvironmentVariables': {'HF_HUB_OFFLINE': '1', 'TOKENIZERS_PARALLELISM': 'false'},
        'RunAtLoad': True, 'KeepAlive': {'SuccessfulExit': False}, 'ThrottleInterval': 30,
        'ProcessType': 'Background',
        'StandardOutPath': str(logs / 'mlx.log'),
        'StandardErrorPath': str(logs / 'mlx.error.log'),
    }
    blob = plistlib.dumps(data)
    if path.exists() and path.read_bytes() != blob:
        raise SystemExit('Existing backend configuration differs; stop and review migration')
    path.write_bytes(blob)
    path.chmod(0o600)
    subprocess.run(['/usr/bin/plutil', '-lint', str(path)], check=True)
    uid = subprocess.check_output(['/usr/bin/id', '-u'], text=True).strip()
    present = subprocess.run(['launchctl', 'print', f'gui/{uid}/{label}'], capture_output=True)
    if present.returncode:
        subprocess.run(['launchctl', 'bootstrap', f'gui/{uid}', str(path)], check=True)
    print('PHYSICAL_BACKEND_INSTALLED: loopback only; not production gateway admission')


if __name__ == '__main__':
    main()
