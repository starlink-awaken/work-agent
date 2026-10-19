#!/usr/bin/env python3
"""Install two quiet user LaunchAgents; no user notifications or cleanup policy."""
from __future__ import annotations

import argparse
from pathlib import Path

from agent_support import install_agent


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--replace', action='store_true')
    args = parser.parse_args()
    home = Path.home()
    python = home / '.local/share/work-agent/venv/bin/python'
    script_root = Path(__file__).resolve().parent
    agents = home / 'Library/LaunchAgents'
    agents.mkdir(exist_ok=True)
    logs = home / 'Library/Logs/WorkAgent'
    logs.mkdir(parents=True, exist_ok=True)
    for suffix, script, schedule in [
        ('health', 'health.py', {'StartInterval': 900}),
        ('snapshot', 'snapshot.py', {'StartCalendarInterval': {'Hour': 3, 'Minute': 15}}),
    ]:
        label = f'com.local.work-agent.studio-{suffix}'
        data = {'Label': label, 'ProgramArguments': [str(python), str(script_root / script)],
                'RunAtLoad': True, 'ProcessType': 'Background',
                'StandardOutPath': str(logs / f'{suffix}.log'),
                'StandardErrorPath': str(logs / f'{suffix}.error.log'), **schedule}
        install_agent(data, replace=args.replace)
        print(f'MONITOR_INSTALLED {label}')


if __name__ == '__main__':
    main()
