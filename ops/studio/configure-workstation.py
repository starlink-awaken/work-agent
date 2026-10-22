#!/usr/bin/env python3
"""Studio 日常工作环境；增量配置，变更前保留本机私有副本。"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import hashlib
import os
import platform
import plistlib
import shutil
import subprocess
import uuid
from pathlib import Path
from agent_support import read_input, same_inputs
from studio_config import base_url, resolve_port


def model_entry_plan(home: Path, port: int) -> dict:
    target = home / 'Desktop/Studio工作台/本地模型管理.webloc'
    if target.parent.resolve() != target.parent:
        raise ValueError('Workbench path must not contain symlinks')
    desired = base_url(port) + '/admin'
    before = read_input(target) if target.exists() or target.is_symlink() else None
    mode = target.stat().st_mode & 0o777 if before else 0o600
    if before:
        data = plistlib.loads(before['raw'])
        if (not isinstance(data, dict) or set(data) != {'URL'}
                or data['URL'] not in {'http://127.0.0.1:18080/admin', 'http://127.0.0.1:8000/admin', desired}
                or mode not in {0o600, 0o644}):
            raise ValueError('Unknown workbench entry requires review; no writes performed')
        unchanged = data == {'URL': desired}
    else:
        unchanged = False
    return {'path': target, 'before': before, 'mode': mode, 'raw': plistlib.dumps({'URL': desired}),
            'unchanged': unchanged}


def update_model_entry(home: Path, port: int, *, prepared: dict | None = None) -> dict:
    plan = prepared or model_entry_plan(home, port)
    target, before = plan['path'], plan['before']
    result = {'path': str(target), 'changed': False, 'mode': oct(plan['mode'])}
    if plan['unchanged']:
        same_inputs({target: before})
        return result
    if before is not None:
        same_inputs({target: before})
    elif target.exists() or target.is_symlink():
        raise RuntimeError('Concurrent model entry creation')
    # No-change returns before any directory, backup or temporary-file writes.
    backup = home / 'Library/Application Support/WorkAgent/backups' / ('workbench-model-entry-' + uuid.uuid4().hex)
    backup.mkdir(parents=True, mode=0o700)
    backup.chmod(0o700)
    def save(path: Path, blob: bytes, mode: int):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
        with os.fdopen(fd, 'wb') as stream:
            os.fchmod(stream.fileno(), mode)
            stream.write(blob); stream.flush(); os.fsync(stream.fileno())
    if before:
        save(backup / 'before.webloc', before['raw'], 0o600)
        save(backup / 'before.sha256', (before['sha256'] + '\n').encode(), 0o600)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name('.model-admin-' + uuid.uuid4().hex + '.pending')
    save(temporary, plan['raw'], plan['mode'])
    try:
        if before:
            same_inputs({target: before})
        elif target.exists() or target.is_symlink():
            raise RuntimeError('Concurrent model entry creation')
        os.replace(temporary, target)
    finally:
        if temporary.exists(): temporary.unlink()
    after = read_input(target)
    if after['sha256'] != hashlib.sha256(plan['raw']).hexdigest() or target.stat().st_mode & 0o777 != plan['mode']:
        raise RuntimeError('Model entry post-write verification failed')
    result.update(changed=True, backup=str(backup))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', required=True)
    parser.add_argument('--mode', choices=['full', 'model-entry'], default='full')
    parser.add_argument('--port', type=int)
    parser.add_argument('--config', type=Path)
    args = parser.parse_args()
    model = subprocess.check_output(['/usr/sbin/sysctl', '-n', 'hw.model'], text=True).strip()
    if platform.system() != 'Darwin' or model != 'Mac17,14':
        raise SystemExit('This configuration targets the authorized Mac Studio Mac17,14 only')
    home = Path.home()
    port = resolve_port(args.port, config_path=args.config)
    entry = model_entry_plan(home, port)  # Refuse unknown entry before other workstation writes.
    if args.mode == 'model-entry':
        print(json.dumps(update_model_entry(home, port, prepared=entry)))
        return
    source = Path(__file__).resolve().parent
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    backup = home / 'Library/Application Support/WorkAgent/backups' / f'workstation-{stamp}'
    backup.mkdir(parents=True, mode=0o700)
    changed: list[str] = []

    def preserve(path: Path) -> None:
        if path.exists():
            target = backup / path.relative_to(home)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            target.chmod(0o600)

    def write(path: Path, content: str, mode: int = 0o600) -> None:
        if path.exists() and path.read_text() == content:
            return
        preserve(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        path.chmod(mode)
        changed.append(str(path.relative_to(home)))

    for directory in ['.cache/zsh', 'Pictures/Screenshots', 'Project', '.config/work-agent']:
        (home / directory).mkdir(parents=True, exist_ok=True)
    (home / '.cache/zsh').chmod(0o700)
    write(home / '.config/work-agent/terminal.zsh', (source / 'terminal.zsh').read_text())
    write(home / '.config/starship.toml', (source / 'starship.toml').read_text())
    zshrc = home / '.zshrc'
    line = '[[ -r "$HOME/.config/work-agent/terminal.zsh" ]] && source "$HOME/.config/work-agent/terminal.zsh"'
    previous = zshrc.read_text() if zshrc.exists() else ''
    if line not in previous:
        write(zshrc, previous + '\n# WorkAgent interactive terminal\n' + line + '\n')
    zshenv = home / '.zshenv'
    env_line = '[[ -r "$HOME/.config/work-agent/env.zsh" ]] && source "$HOME/.config/work-agent/env.zsh"'
    previous_env = zshenv.read_text() if zshenv.exists() else ''
    if env_line not in previous_env:
        write(zshenv, previous_env + '\n# WorkAgent paths for interactive and SSH commands\n' + env_line + '\n')
    subprocess.run([str(home / '.local/bin/uv'), 'python', 'install', '3.12', '--default', '--offline'],
                   check=True, env={**os.environ, 'PATH': str(home / '.local/bin') + os.pathsep
                                    + os.environ.get('PATH', '')})
    uvx = home / '.local/bin/uvx'
    old_wrapper = '#!/bin/sh\nexec "$HOME/.local/bin/uv" tool run "$@"\n'
    if not uvx.exists() or uvx.read_bytes() == old_wrapper.encode():
        write(uvx, '#!/bin/sh\ncase "${1:-}" in\n  --version|-V) exec "$HOME/.local/bin/uv" --version ;;\nesac\nexec "$HOME/.local/bin/uv" tool run "$@"\n', mode=0o755)

    def color(red: int, green: int, blue: int) -> dict:
        return {'Red Component': red / 255, 'Green Component': green / 255,
                'Blue Component': blue / 255, 'Alpha Component': 1, 'Color Space': 'sRGB'}

    profiles = []
    for name, guid, directory in [
        ('Studio', '8B0F21AD-169E-456D-8A62-4B3565411861', home),
        ('WorkAgent', '8B0F21AD-169E-456D-8A62-4B3565411862', home / 'Project/work-agent'),
    ]:
        profiles.append({
            'Name': name, 'Guid': guid, 'Custom Command': 'No',
            'Custom Directory': 'Yes', 'Working Directory': str(directory),
            'Normal Font': 'JetBrainsMonoNFM-Regular 14', 'Use Non-ASCII Font': False,
            'Columns': 120, 'Rows': 36, 'Terminal Type': 'xterm-256color',
            'Scrollback Lines': 100000, 'Unlimited Scrollback': False,
            'Silence Bell': True, 'Visual Bell': True, 'Left Option Key': 2,
            'Right Option Key': 0, 'Transparency': 0, 'Blinking Cursor': False,
            'Background Color': color(30, 30, 46), 'Foreground Color': color(205, 214, 244),
            'Cursor Color': color(137, 180, 250), 'Selection Color': color(69, 71, 90),
            'Tags': ['WorkAgent'],
        })
    write(home / 'Library/Application Support/iTerm2/DynamicProfiles/WorkAgent.json',
          json.dumps({'Profiles': profiles}, ensure_ascii=False, indent=2) + '\n')

    editor_settings = {
        'terminal.integrated.defaultProfile.osx': 'zsh',
        'terminal.integrated.fontFamily': 'JetBrainsMono Nerd Font Mono',
        'terminal.integrated.fontSize': 14,
        'terminal.integrated.scrollback': 10000,
        'editor.bracketPairColorization.enabled': True,
        'telemetry.telemetryLevel': 'off',
        'python.defaultInterpreterPath': str(home / '.local/bin/python3'),
        '[python]': {'editor.defaultFormatter': 'charliermarsh.ruff'},
    }
    for editor in ('Code', 'Cursor'):
        settings_path = home / f'Library/Application Support/{editor}/User/settings.json'
        settings = json.loads(settings_path.read_text()) if settings_path.exists() else {}
        for key, value in editor_settings.items():
            if isinstance(value, dict):
                settings.setdefault(key, {}).update(value)
            else:
                settings[key] = value
        write(settings_path, json.dumps(settings, ensure_ascii=False, indent=2) + '\n')

    preferences = [
        ('com.googlecode.iterm2', 'Default Bookmark Guid', '-string', profiles[0]['Guid']),
        ('com.googlecode.iterm2', 'PromptOnQuit', '-bool', 'true'),
        ('com.googlecode.iterm2', 'QuitWhenAllWindowsClosed', '-bool', 'false'),
        ('NSGlobalDomain', 'AppleShowAllExtensions', '-bool', 'true'),
        ('com.apple.finder', 'ShowPathbar', '-bool', 'true'),
        ('com.apple.finder', 'ShowStatusBar', '-bool', 'true'),
        ('com.apple.screencapture', 'location', '-string', str(home / 'Pictures/Screenshots')),
        ('com.apple.screencapture', 'type', '-string', 'png'),
    ]
    prior = []
    for domain, key, kind, value in preferences:
        old = subprocess.run(['/usr/bin/defaults', 'read', domain, key], check=False, capture_output=True, text=True)
        prior.append({'domain': domain, 'key': key, 'existed': old.returncode == 0,
                      'value': old.stdout.strip() if old.returncode == 0 else None})
    write(backup / 'preferences-before.json', json.dumps(prior, indent=2) + '\n')
    for domain, key, kind, value in preferences:
        subprocess.run(['/usr/bin/defaults', 'write', domain, key, kind, value], check=True)

    # Rectangle's standard Ctrl+Option bindings; system privacy consent stays native.
    rectangle_keys = {'leftHalf': 123, 'rightHalf': 124, 'topHalf': 126,
                      'bottomHalf': 125, 'maximize': 36}
    rect_before = []
    for action, code in rectangle_keys.items():
        old = subprocess.run(['/usr/bin/defaults', 'read', 'com.knollsoft.Rectangle', action],
                             check=False, capture_output=True, text=True)
        rect_before.append({'action': action, 'existed': old.returncode == 0,
                            'value': old.stdout.strip() if old.returncode == 0 else None})
        subprocess.run(['/usr/bin/defaults', 'write', 'com.knollsoft.Rectangle', action,
                        '-dict', 'keyCode', '-int', str(code), 'modifierFlags', '-int', '786432'],
                       check=True)
    write(backup / 'rectangle-before.json', json.dumps(rect_before, indent=2) + '\n')

    git_config = home / '.gitconfig'
    preserve(git_config)
    for key, value in {
        'init.defaultBranch': 'main', 'pull.ff': 'only', 'push.default': 'simple',
        'core.pager': 'delta', 'interactive.diffFilter': 'delta --color-only',
        'delta.navigate': 'true', 'merge.conflictstyle': 'zdiff3',
    }.items():
        subprocess.run(['/usr/bin/git', 'config', '--global', key, value], check=True)
    subprocess.run(['/opt/homebrew/bin/git-lfs', 'install', '--skip-repo'], check=True)
    docker_config = home / '.docker/config.json'
    docker = json.loads(docker_config.read_text()) if docker_config.exists() else {}
    extra = docker.setdefault('cliPluginsExtraDirs', [])
    if '/opt/homebrew/lib/docker/cli-plugins' not in extra:
        extra.append('/opt/homebrew/lib/docker/cli-plugins')
        write(docker_config, json.dumps(docker, indent=2) + '\n')
    desk = home / 'Desktop/Studio工作台'
    desk.mkdir(parents=True, exist_ok=True)
    for name, target in {
        '工程': home / 'Project/work-agent',
        '使用说明.md': home / 'Project/work-agent/docs/STUDIO_WORKSTATION.md',
        'iTerm.app': home / 'Applications/iTerm.app',
        'Visual Studio Code.app': home / 'Applications/Visual Studio Code.app',
        'LM Studio.app': Path('/Applications/LM Studio.app'),
    }.items():
        link = desk / name
        if not link.exists() and not link.is_symlink():
            link.symlink_to(target)
    model_entry = update_model_entry(home, port, prepared=entry)
    if model_entry['changed']:
        changed.append(str(entry['path'].relative_to(home)))
    for name, url in {'GitHub工程': 'https://github.com/starlink-awaken/work-agent'}.items():
        write(desk / f'{name}.webloc', plistlib.dumps({'URL': url}).decode())
    receipt = {'observed_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'machine_model': model,
               'changed_files': changed, 'backup_directory': str(backup),
               'permissions': 'macOS privacy grants and account logins require their native user flows'}
    target = home / 'Library/Application Support/WorkAgent/workstation-config.json'
    write(target, json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
