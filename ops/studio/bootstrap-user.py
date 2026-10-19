#!/usr/bin/env python3
"""Configure the Studio user's paths and private state, preserving existing files."""
from __future__ import annotations

import platform
from pathlib import Path


def main() -> None:
    if platform.system() != 'Darwin' or platform.machine() != 'arm64':
        raise SystemExit('Requires Apple Silicon macOS')
    home = Path.home()
    directories = [
        '.config/work-agent', '.local/bin', '.local/share/work-agent',
        'Library/Application Support/WorkAgent', 'Library/Logs/WorkAgent',
    ]
    for name in directories:
        path = home / name
        path.mkdir(parents=True, exist_ok=True)
        path.chmod(0o700)
    snapshot_root = home / 'Library/Application Support/WorkAgent/config-snapshots'
    snapshot_root.mkdir(parents=True, exist_ok=True)
    snapshot_root.chmod(0o700)
    snapshot_link = home / '.local/share/work-agent/config-snapshots'
    if snapshot_link.is_symlink():
        if snapshot_link.resolve() != snapshot_root:
            raise SystemExit('Existing snapshot link points elsewhere')
    elif snapshot_link.exists():
        raise SystemExit('Existing snapshot path needs review')
    else:
        snapshot_link.symlink_to(snapshot_root, target_is_directory=True)
    environment = home / '.config/work-agent/env.zsh'
    content = '''# Managed WorkAgent tool paths. Secrets and proxy credentials belong elsewhere.
typeset -U path
path=("$HOME/.local/bin" "$HOME/.local/share/work-agent/tools/node-v24.22.0-darwin-arm64/bin" /opt/homebrew/bin /opt/homebrew/sbin $path)
export PATH
export WORK_AGENT_STATE_ROOT="$HOME/Library/Application Support/WorkAgent"
export WORK_AGENT_LOG_ROOT="$HOME/Library/Logs/WorkAgent"

[[ -r "$HOME/.config/work-agent/proxy.zsh" ]] && source "$HOME/.config/work-agent/proxy.zsh"
'''
    if environment.exists() and environment.read_text() != content:
        raise SystemExit('Existing managed environment differs; review before replacing')
    environment.write_text(content)
    environment.chmod(0o600)
    source_line = '[[ -r "$HOME/.config/work-agent/env.zsh" ]] && source "$HOME/.config/work-agent/env.zsh"'
    for name in ('.zprofile', '.zshrc'):
        path = home / name
        existing = path.read_text() if path.exists() else ''
        if source_line not in existing:
            if existing:
                backup = path.with_name(name + '.pre-work-agent')
                if not backup.exists():
                    backup.write_text(existing)
                    backup.chmod(0o600)
            with path.open('a') as output:
                output.write('\n# WorkAgent user environment\n' + source_line + '\n')
    print('USER_BOOTSTRAP_OK')


if __name__ == '__main__':
    main()
