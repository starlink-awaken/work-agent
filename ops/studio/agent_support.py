"""Small, reversible installer for WorkAgent-owned user LaunchAgents."""
from __future__ import annotations

import datetime as dt
import os
import plistlib
import subprocess
import time
from pathlib import Path


def _bootstrap(domain: str, path: Path) -> None:
    # launchd can acknowledge bootout before its removal finishes. Retry only
    # that observed EIO transition; report every terminal failure to the caller.
    deadline = time.monotonic() + 30
    while True:
        result = subprocess.run(['launchctl', 'bootstrap', domain, str(path)],
                                check=False, capture_output=True, text=True)
        if result.returncode == 0:
            return
        if result.returncode != 5 or time.monotonic() >= deadline:
            raise subprocess.CalledProcessError(result.returncode, result.args,
                                                output=result.stdout, stderr=result.stderr)
        time.sleep(0.5)


def install_agent(data: dict, *, replace: bool = False) -> None:
    label = data['Label']
    if not label.startswith('com.local.work-agent.') or '/' in label:
        raise ValueError('LaunchAgent label is outside WorkAgent scope')
    home = Path.home()
    path = home / 'Library/LaunchAgents' / f'{label}.plist'
    path.parent.mkdir(exist_ok=True)
    blob = plistlib.dumps(data)
    previous = path.read_bytes() if path.exists() else None
    changed = previous is not None and previous != blob
    if changed and not replace:
        raise SystemExit(f'Existing {label} differs; use --replace after reviewing the deployment')
    pending = path.with_suffix('.pending')
    pending.write_bytes(blob)
    pending.chmod(0o600)
    subprocess.run(['/usr/bin/plutil', '-lint', str(pending)], check=True)
    domain = f'gui/{os.getuid()}'
    service = f'{domain}/{label}'
    present = subprocess.run(['launchctl', 'print', service], check=False, capture_output=True)
    if changed:
        backups = home / 'Library/Application Support/WorkAgent/backups'
        backups.mkdir(parents=True, exist_ok=True)
        backups.chmod(0o700)
        stamp = dt.datetime.now(dt.UTC).strftime('%Y%m%dT%H%M%S.%fZ')
        backup = backups / f'{label}-{stamp}.plist'
        backup.write_bytes(previous)
        backup.chmod(0o600)
        if present.returncode == 0:
            subprocess.run(['launchctl', 'bootout', service], check=True)
    pending.replace(path)
    if present.returncode != 0 or changed:
        try:
            _bootstrap(domain, path)
        except subprocess.CalledProcessError:
            if changed:
                path.write_bytes(previous)
                path.chmod(0o600)
                _bootstrap(domain, path)
            raise
    print(f'LAUNCH_AGENT_INSTALLED {label}')
