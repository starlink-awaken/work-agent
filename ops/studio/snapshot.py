#!/usr/bin/env python3
"""Append-only local configuration snapshot, without credentials or model weights."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import tarfile
from pathlib import Path


def main() -> None:
    home = Path.home()
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    base = home / 'Library/Application Support/WorkAgent/config-snapshots'
    base.mkdir(parents=True, exist_ok=True)
    base.chmod(0o700)
    selected = [
        home / '.config/work-agent/env.zsh',
        home / '.config/work-agent/requirements.lock',
        home / '.config/work-agent/proxy.zsh',
        home / '.config/work-agent/proxy-before.json',
        home / '.config/work-agent/terminal.zsh',
        home / '.config/starship.toml',
        home / 'Library/Application Support/iTerm2/DynamicProfiles/WorkAgent.json',
        home / 'Library/Application Support/Code/User/settings.json',
        home / 'Library/Application Support/Cursor/User/settings.json',
        home / 'Project/WorkAgent.code-workspace',
        home / 'Project/work-agent/config/studio.json',
        home / 'Project/work-agent/ops/studio',
    ]
    archive = base / f'{stamp}.tar.gz'
    with tarfile.open(archive, 'x:gz') as output:
        for path in selected:
            if path.exists():
                output.add(path, arcname=str(path.relative_to(home)), recursive=True,
                           filter=lambda info: None if '__pycache__' in info.name else info)
    archive.chmod(0o600)
    receipt = {'archive': archive.name, 'sha256': hashlib.sha256(archive.read_bytes()).hexdigest(),
               'scope': 'allowlisted local config only; no off-device backup claim'}
    archive.with_suffix('.receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
    archive.with_suffix('.receipt.json').chmod(0o600)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
