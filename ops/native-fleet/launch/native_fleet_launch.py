#!/usr/bin/env python3
"""Fixed N4 native helper launcher; no arguments prints help without file reads."""
import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import pwd
import re
import stat
import subprocess
import sys

UID = 501
MODEL = 'Mac17,6'
CELLAR = Path('/opt/homebrew/Cellar/python@3.15/3.15.0/Frameworks/Python.framework/Versions/3.15/bin/python3.15')
CODE_PIN = '6a60e064bfabe5fcf0ca834f54cefc5ac5ffbd830346687df0472dea8c5e4868'
YAML_PIN = 'a2f3be34b7316c6a745702af9371e0642ee97f67dcedea66b9bcf2d0406db221'
MODES = ('plan-watch', 'plan-metrics', 'plan-cmd', 'cache-dashboard',
         'cache-inventory', 'cache-swiftbar', 'collect-watch', 'collect-metrics')
ALIASES = {i: i for i in ('mbp', 'y7000p', 'embp2014', 'tencent-sh', 'tencent-sv',
                         'aly', 'bj-aly', 'bd-bj', 'bwg2', 'bwg3', 'hk-vm', 'gcp', 'studio')}
ALIASES['mac-mini'] = 'mini'
LIMIT = 1024 * 1024
HELP = 'usage: native_fleet_launch.py --manifest <private launch.json> <mode>\nmodes: ' + ', '.join(MODES)


class Rejected(Exception):
    """A fixed public reason, never underlying private data."""


def require(condition, reason='INVALID'):
    if not condition:
        raise Rejected(reason)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True).encode()


def hexpin(value):
    require(type(value) is str and re.fullmatch('[0-9a-f]{64}', value) is not None)
    return value


def pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, 'JSON_INVALID')
        result[key] = value
    return result


def nonfinite(_value):
    raise Rejected('JSON_INVALID')


def finite_float(value):
    result = float(value)
    require(math.isfinite(result), 'JSON_INVALID')
    return result


def parse(raw):
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite,
                      parse_float=finite_float)


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def safe_stat(info, directory=False, private=False):
    require((stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)), 'FILE_TYPE')
    require(info.st_uid in (0, UID) and not info.st_mode & 0o022, 'FILE_PERMISSIONS')
    if private:
        require(not info.st_mode & 0o077, 'FILE_PRIVATE')


def parents(path):
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)), 'PATH_INVALID')
    snapshots = []
    for parent in reversed(path.parents):
        info = parent.lstat()
        safe_stat(info, directory=True)
        snapshots.append((parent, stamp(info)))
    return snapshots


def unchanged(snapshots):
    require(all(stamp(path.lstat()) == old for path, old in snapshots), 'FILE_CHANGED')


def read_file(path, expected=None, private=False, executable=None):
    """Bounded no-follow nonblocking read with directory and inode stability checks."""
    path = Path(path)
    snapshots = parents(path)
    before = path.lstat()
    safe_stat(before, private=private)
    require(before.st_size <= LIMIT, 'FILE_SIZE')
    if executable is not None:
        require(bool(before.st_mode & 0o111) == executable, 'FILE_MODE')
    fd = os.open(str(path), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        require(stamp(os.fstat(fd)) == stamp(before), 'FILE_CHANGED')
        chunks = []
        total = 0
        while True:
            chunk = os.read(fd, min(65536, LIMIT + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            require(total <= LIMIT, 'FILE_SIZE')
        raw = b''.join(chunks)
        require(stamp(os.fstat(fd)) == stamp(before), 'FILE_CHANGED')
    finally:
        os.close(fd)
    require(stamp(path.lstat()) == stamp(before), 'FILE_CHANGED')
    unchanged(snapshots)
    if expected is not None:
        require(digest(raw) == hexpin(expected), 'HASH_MISMATCH')
    return raw


def directory_names(path):
    snapshots = parents(path)
    info = path.lstat()
    safe_stat(info, directory=True)
    with os.scandir(str(path)) as entries:
        names = []
        for entry in entries:
            names.append(entry.name)
            require(len(names) <= 32, 'DIRECTORY_CONTENTS')
    require(stamp(path.lstat()) == stamp(info), 'FILE_CHANGED')
    unchanged(snapshots)
    return set(names)


def host_home():
    require(os.getuid() == UID and os.geteuid() == UID, 'HOST_UID')
    lib = ctypes.CDLL(None, use_errno=True)
    size = ctypes.c_size_t(128)
    value = ctypes.create_string_buffer(size.value)
    require(lib.sysctlbyname(b'hw.model', value, ctypes.byref(size), None, 0) == 0, 'HOST_MODEL')
    require(value.value.decode('ascii') == MODEL, 'HOST_MODEL')
    return Path(pwd.getpwuid(UID).pw_dir)


def exact_path(value, expected):
    require(type(value) is str and value == str(expected), 'PATH_INVALID')
    return expected


def child_path(value, parent, pattern):
    require(type(value) is str, 'PATH_INVALID')
    path = Path(value)
    require(path.parent == parent and re.fullmatch(pattern, path.name) is not None
            and value == str(path), 'PATH_INVALID')
    return path


def check_policy(raw):
    policy = parse(raw)
    require(type(policy) is dict and set(policy) == {'schema_version', 'machines'}, 'POLICY_INVALID')
    require(policy['schema_version'] == 'native-fleet.policy/v2', 'POLICY_INVALID')
    rows = policy['machines']
    require(type(rows) is list and len(rows) == 14, 'POLICY_INVALID')
    found = set()
    allowed_keys = set('id ssh_alias os role provider region ip ipv6 maintenance optional node_prefix services note allowed_actions inventory_only'.split())
    inventory = {'y7000p', 'embp2014', 'gcp', 'studio'}
    for row in rows:
        require(type(row) is dict and not set(row) - allowed_keys, 'POLICY_INVALID')
        ident = row.get('id')
        require(type(ident) is str and ident in ALIASES and ident not in found, 'POLICY_INVALID')
        found.add(ident)
        require(row.get('ssh_alias') == ALIASES[ident], 'POLICY_INVALID')
        for flag, expected in (('maintenance', ident == 'aly'),
                               ('optional', ident == 'embp2014'),
                               ('inventory_only', ident in inventory)):
            actual = row.get(flag, False)
            require(type(actual) is bool and actual == expected, 'POLICY_INVALID')
        actions = [] if ident in inventory or ident == 'aly' else ['watch', 'metrics']
        require(row.get('allowed_actions') == actions, 'POLICY_INVALID')
    require(found == set(ALIASES), 'POLICY_INVALID')


def check_runtime_startup(runtime):
    """Reject unpinned getpath inputs and constrain each no-follow symlink hop."""
    python = runtime / 'bin/python'
    snapshots = []
    for directory, expected in (
            (runtime, {'.gitignore', 'bin', 'include', 'lib', 'pyvenv.cfg'}),
            (python.parent, {'Activate.ps1', 'activate', 'activate.csh', 'activate.fish',
                             'python', 'python3', 'python3.15'}),
            (runtime / 'lib', {'python3.15'}),
            (runtime / 'lib/python3.15', {'site-packages'})):
        before = directory.lstat()
        names = directory_names(directory)
        require(not any(name.lower().endswith('._pth') for name in names), 'RUNTIME_STARTUP')
        require(names == expected, 'RUNTIME_CONTENTS')
        snapshots.append((directory, stamp(before)))
    current = python
    seen = set()
    while current != CELLAR:
        require(current.parent == python.parent and current not in seen, 'RUNTIME_INVALID')
        seen.add(current)
        snapshots.extend(parents(current))
        before = current.lstat()
        require(stat.S_ISLNK(before.st_mode) and before.st_uid in (0, UID), 'RUNTIME_INVALID')
        target = os.readlink(str(current))
        snapshots.append((current, stamp(before)))
        if os.path.isabs(target):
            require(target == str(CELLAR), 'RUNTIME_INVALID')
            current = CELLAR
        else:
            require(target not in ('', '.', '..') and '/' not in target, 'RUNTIME_INVALID')
            current = python.parent / target
    require(python.resolve(strict=True) == CELLAR, 'RUNTIME_INVALID')
    unchanged(snapshots)
    return python


def check_runtime(manifest, runtime):
    python = check_runtime_startup(runtime)
    read_file(CELLAR, manifest['interpreter_sha256'], executable=True)
    read_file(runtime / 'pyvenv.cfg', manifest['pyvenv_cfg_sha256'])
    pins = manifest['pyyaml_files']
    require(type(pins) is list and len(pins) == 17 and digest(canonical(pins)) == YAML_PIN, 'RUNTIME_INVALID')
    site = runtime / 'lib/python3.15/site-packages'
    require(directory_names(site) == {'yaml'}, 'RUNTIME_CONTENTS')
    expected = {pin['name'] for pin in pins}
    require(len(expected) == 17 and directory_names(site / 'yaml') == expected, 'RUNTIME_CONTENTS')
    for pin in pins:
        require(type(pin) is dict and set(pin) == {'name', 'sha256'}
                and re.fullmatch(r'[a-z_]+\.py', pin['name']) is not None, 'RUNTIME_INVALID')
        read_file(site / 'yaml' / pin['name'], pin['sha256'], executable=False)
    return python


def ssh_paths(manifest, manifest_path, collect):
    if not collect:
        # Only lstat absence; never open or read these explicit plan placeholders.
        result = [manifest_path.parent / 'absent-ssh-config', manifest_path.parent / 'absent-known-hosts']
        for path in result:
            try:
                path.lstat()
            except FileNotFoundError:
                continue
            raise Rejected('PLAN_PLACEHOLDER_EXISTS')
        return result
    paths = []
    for key in ('ssh_config', 'known_hosts'):
        item = manifest[key]
        require(type(item) is dict and set(item) == {'path', 'sha256'}, 'SSH_INPUT_INVALID')
        require(type(item['path']) is str, 'SSH_INPUT_INVALID')
        path = Path(item['path'])
        read_file(path, item['sha256'])
        paths.append(path)
    return paths


def validate(manifest_path, mode):
    home = host_home()
    manifest = parse(read_file(manifest_path, private=True))
    fields = {'schema', 'activation_enabled', 'migration_ready', 'expected_uid', 'expected_model',
              'launcher_sha256', 'release_root', 'release_id', 'installation_manifest_sha256',
              'runtime_root', 'interpreter_sha256', 'pyvenv_cfg_sha256', 'pyyaml_files',
              'policy_sha256', 'state_root', 'ssh_config', 'known_hosts'}
    require(type(manifest) is dict and set(manifest) == fields, 'MANIFEST_INVALID')
    require(manifest['schema'] == 'work-agent.native-fleet-launch/v1', 'MANIFEST_INVALID')
    for key in ('activation_enabled', 'migration_ready'):
        require(type(manifest[key]) is bool, 'MANIFEST_INVALID')
    require(type(manifest['expected_uid']) is int and manifest['expected_uid'] == UID
            and manifest['expected_model'] == MODEL, 'HOST_PIN')
    for key in ('ssh_config', 'known_hosts'):
        item = manifest[key]
        if item is not None:
            require(type(item) is dict and set(item) == {'path', 'sha256'}, 'SSH_INPUT_INVALID')
            require(type(item['path']) is str and Path(item['path']).is_absolute()
                    and item['path'] == os.path.normpath(item['path']), 'SSH_INPUT_INVALID')
            hexpin(item['sha256'])
    collect = mode.startswith('collect-')
    require(not collect or (manifest['activation_enabled'] and manifest['migration_ready']), 'INACTIVE')
    launcher = Path(__file__).absolute()
    read_file(launcher, manifest['launcher_sha256'])
    base = home / '.local/share/native-fleet'
    release = exact_path(manifest['release_root'], base / 'releases' / hexpin(manifest['release_id']))
    runtime = child_path(manifest['runtime_root'], base / 'runtimes', r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}')
    state = exact_path(manifest['state_root'], home / '.local/log')
    source = parse(read_file(launcher.parent / 'code-manifest.json', CODE_PIN))
    install = parse(read_file(release / 'installation-manifest.json', manifest['installation_manifest_sha256']))
    require(type(install) is dict and install.get('status') == 'STAGED_INACTIVE'
            and install.get('activation_enabled') is False, 'INSTALL_STATE')
    require(install.get('uid') == UID and install.get('model') == MODEL
            and install.get('release') == str(release) and install.get('runtime') == str(runtime)
            and install.get('release_id') == manifest['release_id'], 'INSTALL_PIN')
    inputs = install['inputs']
    require(digest(canonical(inputs)) == manifest['release_id'], 'INSTALL_PIN')
    require(inputs['code_manifest_sha256'] == CODE_PIN
            and inputs['policy_sha256'] == manifest['policy_sha256']
            and inputs['interpreter_sha256'] == manifest['interpreter_sha256']
            and inputs['pyyaml_files'] == manifest['pyyaml_files'], 'INSTALL_PIN')
    files = source['files']
    require(type(files) is list and len(files) == 9, 'CODE_PIN')
    require(inputs['code_sha256'] == {item['bundle_path']: item['candidate_sha256'] for item in files}, 'CODE_PIN')
    for item in files:
        relative = Path(item['bundle_path']).relative_to('files')
        read_file(release / 'ClashConfig' / relative, item['candidate_sha256'], executable=item['executable'])
    policy = release / 'ClashConfig/fleet.yaml'
    check_policy(read_file(policy, manifest['policy_sha256']))
    python = check_runtime(manifest, runtime)
    ssh_config, known_hosts = ssh_paths(manifest, manifest_path, collect)
    return {'python': python, 'release': release, 'state': state, 'policy': policy,
            'ssh_config': ssh_config, 'known_hosts': known_hosts}


def build_command(mode, pins):
    require(mode in MODES, 'ARGUMENTS')
    root = pins['release'] / 'ClashConfig'
    argv = [str(pins['python']), '-I', '-B']
    if mode.startswith('cache-'):
        argv += [str(root / 'scripts/fleet_view.py'), '--format', mode[6:]]
        for flag, filename in (('states', 'fleet-states'), ('states-reason', 'fleet-states.reasons.json'),
                               ('metrics', 'fleet-metrics'), ('metrics-reason', 'fleet-metrics.reasons.json')):
            argv += ['--' + flag, str(pins['state'] / filename)]
        argv += ['--policy-file', str(pins['policy'])]
        if mode == 'cache-inventory':
            argv += ['--inventory-yaml', str(pins['policy'])]
        return argv
    action, kind = mode.split('-')
    return argv + [str(root / 'scripts/fleet_native.py'), kind, '--' + ('collect' if action == 'collect' else 'plan'),
                   '--fleet', str(pins['policy']), '--ssh-config', str(pins['ssh_config']),
                   '--known-hosts', str(pins['known_hosts']), '--state-root', str(pins['state']),
                   '--ssh-binary', '/usr/bin/ssh', '--timeout-seconds', '15']


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv == ['--help']:
        print(HELP)
        return 0
    if len(argv) != 3 or argv[0] != '--manifest' or argv[2] not in MODES or argv[1].startswith('-'):
        print('ARGUMENTS', file=sys.stderr)
        return 2
    try:
        path = Path(argv[1])
        require(path.is_absolute(), 'PATH_INVALID')
        pins = validate(path, argv[2])
        result = subprocess.run(build_command(argv[2], pins), shell=False, stdin=subprocess.DEVNULL, check=False)
        return result.returncode if result.returncode >= 0 else 128 - result.returncode
    except Rejected as error:
        print(str(error), file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError, RecursionError):
        print('VALIDATION_FAILED', file=sys.stderr)
    return 2


if __name__ == '__main__':
    raise SystemExit(main())
