"""Small same-domain installer; cross-domain migration remains an explicit operation."""
from __future__ import annotations
import datetime as dt
import hashlib
import os
import plistlib
import re
import stat
import subprocess
import time
import uuid
from pathlib import Path

_UNSPECIFIED = object()


def _bootstrap(domain: str, path: Path) -> None:
    # Retain the existing bounded retry only for launchd's observed removal EIO transition.
    deadline = time.monotonic() + 30
    while True:
        result = subprocess.run(['launchctl', 'bootstrap', domain, str(path)],
                                check=False, capture_output=True, text=True)
        if result.returncode == 0:
            return
        if result.returncode != 5 or time.monotonic() >= deadline:
            raise RuntimeError('LaunchAgent bootstrap failed')
        time.sleep(0.5)


def validate_label(label: str) -> None:
    if not re.fullmatch(r'com\.local\.work-agent\.[A-Za-z0-9_.-]+', label):
        raise ValueError('LaunchAgent label is outside WorkAgent scope')


def agent_present(label: str, domain: str) -> bool:
    validate_label(label)
    if domain not in {'gui', 'user'}:
        raise ValueError('Domain must be gui or user for the current UID')
    result = subprocess.run(['launchctl', 'print', f'{domain}/{os.getuid()}/{label}'],
                            check=False, capture_output=True, text=True)
    if result.returncode == 0:
        return True
    absent = f'Could not find service "{label}" in domain'
    if result.returncode == 113 and absent in result.stderr:
        return False
    raise RuntimeError('LaunchAgent presence is unknown; refusing writes')


def read_input(path: Path) -> dict:
    if path.resolve(strict=True) != path:
        raise ValueError('Symlink input refused')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        if (not stat.S_ISREG(before.st_mode) or before.st_uid != os.getuid()
                or before.st_mode & 0o022 or before.st_size > 16 * 1024 * 1024):
            raise ValueError('Input owner, mode or type is invalid')
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read(16 * 1024 * 1024 + 1)
        after = os.fstat(fd)
        identity = lambda value: (value.st_dev, value.st_ino, value.st_size,
                                  value.st_mtime_ns, value.st_ctime_ns)
        if identity(before) != identity(after):
            raise RuntimeError('Input changed during read')
        return {'raw': raw, 'sha256': hashlib.sha256(raw).hexdigest(), 'identity': identity(before)}
    finally:
        os.close(fd)


def same_inputs(inputs: dict) -> None:
    # Observed direct dependencies only; not a whole-import-graph guarantee or cross-process CAS.
    for path, expected in inputs.items():
        actual = read_input(path)
        if actual['identity'] != expected['identity'] or actual['sha256'] != expected['sha256']:
            raise RuntimeError('Observed execution dependency changed')


def _write(path: Path, blob: bytes) -> None:
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(blob)
        stream.flush()
        os.fsync(stream.fileno())


def _replace(path: Path, blob: bytes, expected: dict | None) -> None:
    pending = path.with_name('.' + path.name + '-' + uuid.uuid4().hex + '.pending')
    _write(pending, blob)
    try:
        subprocess.run(['/usr/bin/plutil', '-lint', str(pending)], check=True,
                       capture_output=True, text=True)
        if expected is not None:
            same_inputs({path: expected})
        elif path.exists() or path.is_symlink():
            raise RuntimeError('Concurrent plist creation')
        os.replace(pending, path)
    finally:
        if pending.exists():
            pending.unlink()


def install_agent(data: dict, *, replace: bool = False, domain: str = 'gui',
                  execution_inputs=(), expected_plist=_UNSPECIFIED) -> str:
    label = data['Label']
    validate_label(label)
    if domain not in {'gui', 'user'}:
        raise ValueError('Domain must be gui or user for the current UID')
    # Both exact-label lookups precede all directory/pending/backup/plist writes.
    present = agent_present(label, domain)
    if agent_present(label, 'user' if domain == 'gui' else 'gui'):
        raise RuntimeError('Same label is loaded in the other domain; explicit migration required')
    home = Path.home()
    path = home / 'Library/LaunchAgents' / f'{label}.plist'
    previous = read_input(path) if path.exists() or path.is_symlink() else None
    if expected_plist is not _UNSPECIFIED:
        if expected_plist is None:
            if previous is not None:
                raise RuntimeError('Concurrent plist creation after planning')
        else:
            same_inputs({path: expected_plist})
    deps = (dict(execution_inputs) if isinstance(execution_inputs, dict)
            else {Path(p): read_input(Path(p)) for p in execution_inputs})
    same_inputs(deps)
    if previous is not None and plistlib.loads(previous['raw']) == data:
        if not present:
            raise RuntimeError('Unchanged plist is not loaded; explicit recovery required')
        print(f'LAUNCH_AGENT_UNCHANGED {label} {domain}')
        return 'UNCHANGED'
    if previous is not None and not replace:
        raise SystemExit('Existing LaunchAgent differs; review and use --replace')
    blob = plistlib.dumps(data)
    if path.parent.resolve() != path.parent:
        raise ValueError('LaunchAgent directory must not use symlinks')
    path.parent.mkdir(parents=True, exist_ok=True)
    # Callers must not create these directories before the two-domain preflight.
    logs = home / 'Library/Logs/WorkAgent'
    logs.mkdir(parents=True, exist_ok=True)
    if previous is not None:
        backups = home / 'Library/Application Support/WorkAgent/backups'
        backups.mkdir(parents=True, exist_ok=True)
        backups.chmod(0o700)
        stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        _write(backups / f'{label}-{stamp}-{uuid.uuid4().hex}.plist', previous['raw'])
    bootout_attempted = False
    bootstrap_attempted = False
    new_input = None
    try:
        if present:
            bootout_attempted = True
            result = subprocess.run(['launchctl', 'bootout', f'{domain}/{os.getuid()}/{label}'],
                                    check=False, capture_output=True, text=True)
            if result.returncode:
                raise RuntimeError('LaunchAgent bootout failed')
        same_inputs(deps)
        _replace(path, blob, previous)
        new_input = read_input(path)
        same_inputs(deps)
        bootstrap_attempted = True
        _bootstrap(f'{domain}/{os.getuid()}', path)
    except Exception as primary:
        rollback = 'ROLLBACK_NOT_COMPLETE'
        try:
            if bootstrap_attempted and agent_present(label, domain):
                raise RuntimeError('Failed bootstrap left a loaded job; explicit recovery required')
            if previous is not None:
                if new_input is not None:
                    _replace(path, previous['raw'], new_input)
                else:
                    same_inputs({path: previous})
                # Never execute changed code just because the old plist bytes can be restored.
                same_inputs(deps)
                if bootout_attempted and not agent_present(label, domain):
                    _bootstrap(f'{domain}/{os.getuid()}', path)
                rollback = 'ORIGINAL_CONFIGURATION_RESTORED'
            elif new_input is not None:
                # Keep the owned new plist for diagnosis; no unknown old configuration exists.
                rollback = 'NEW_PLIST_RETAINED_NOT_VERIFIED'
        except Exception:
            pass
        raise RuntimeError(f'LaunchAgent install failed; {rollback}') from primary
    print(f'LAUNCH_AGENT_INSTALLED {label} {domain}')
    return 'INSTALLED'
