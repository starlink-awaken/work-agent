#!/usr/bin/env python3
"""Install two quiet user LaunchAgents; no user notifications or cleanup policy."""
from __future__ import annotations

import plistlib
import subprocess
from pathlib import Path


def main() -> None:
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
        path = agents / f'{label}.plist'
        data = {'Label': label, 'ProgramArguments': [str(python), str(script_root / script)],
                'RunAtLoad': True, 'ProcessType': 'Background',
                'StandardOutPath': str(logs / f'{suffix}.log'),
                'StandardErrorPath': str(logs / f'{suffix}.error.log'), **schedule}
        blob = plistlib.dumps(data)
        if path.exists() and path.read_bytes() != blob:
            raise SystemExit(f'Existing LaunchAgent differs: {label}; review before replacing')
        path.write_bytes(blob)
        path.chmod(0o600)
        subprocess.run(['/usr/bin/plutil', '-lint', str(path)], check=True)
        uid = subprocess.check_output(['/usr/bin/id', '-u'], text=True).strip()
        domain = f'gui/{uid}'
        present = subprocess.run(['launchctl', 'print', f'{domain}/{label}'], capture_output=True)
        if present.returncode:
            subprocess.run(['launchctl', 'bootstrap', domain, str(path)], check=True)
        print(f'MONITOR_INSTALLED {label}')


if __name__ == '__main__':
    main()
